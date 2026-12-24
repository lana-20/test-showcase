"""Who may do what: accounts, sessions, and one customer's data kept from another."""

import datetime as dt
import time
import uuid

import allure
import pytest

from answers import INVALID, ok, problem
from store_api import CARD, CASES

NO_TOKEN = "Send a session token: Authorization: Bearer <token>."
BAD_TOKEN = "The session token is unknown or has expired."


@pytest.mark.parametrize("method, path", CASES["protected"])
def test_needs_a_session(guest, method, path):
    allure.dynamic.title(f"{method} /{path} needs a session")
    response = guest.send(method, path)
    problem(response, 401, NO_TOKEN)
    assert response.headers["www-authenticate"] == 'Bearer realm="morpho-market"'
    problem(guest.signed_in_with("made-up-token").send(method, path), 401, BAD_TOKEN)


@allure.title("the catalog needs no session")
def test_catalog_is_public(guest):
    ok(guest.products())


@allure.title("a session ends when it expires")
def test_session_expires(guest, customer):
    session = ok(guest.sign_in(customer.email, customer.password, ttlSeconds=1), 201)
    short_lived = guest.signed_in_with(session["token"])
    ok(short_lived.cart())
    deadline = time.monotonic() + 5
    while short_lived.cart().status_code == 200 and time.monotonic() < deadline:
        time.sleep(0.1)  # an explicit wait: it ends as soon as the session does
    assert dt.datetime.now(dt.timezone.utc) >= dt.datetime.fromisoformat(session["expiresAt"])
    problem(short_lived.cart(), 401, BAD_TOKEN)
    ok(customer.api.cart())  # the longer session is untouched


@allure.title("a session ends at sign-out")
def test_sign_out(api):
    ok(api.sign_out(), 204)
    problem(api.cart(), 401, BAD_TOKEN)


@allure.title("a wrong password and an unknown email get the same answer")
def test_wrong_sign_in(guest, customer):
    wrong = "The email or the password is wrong."
    problem(guest.sign_in(customer.email, "not the password"), 401, wrong)
    problem(guest.sign_in("nobody@example.com", customer.password), 401, wrong)


@allure.title("an account answers with no password in it")
def test_account(guest):
    email = f"Ada.{uuid.uuid4()}@Example.com"
    account = ok(guest.register(email, "correct horse battery"), 201)
    assert account == {"id": account["id"], "email": email.lower()}


@allure.title("an email can have one account")
def test_one_account(guest, customer):
    problem(guest.register(customer.email.upper(), "another password"), 409, "That email already has an account.")


@allure.title("an account needs a valid email and a long enough password")
def test_invalid_account(guest):
    problem(guest.register("ada", "short"), 422, INVALID, {
        "email": "Enter a valid email address.", "password": "Use at least 8 characters."})


@allure.title("a customer can't see another's cart or orders")
def test_other_customer(ready_to_pay, new_customer):
    order = ok(ready_to_pay.place_order(CARD), 201)
    ok(ready_to_pay.add(product="pins", quantity=1), 201)
    other = new_customer().api
    # The same answer as an order that doesn't exist: it gives nothing away.
    problem(other.order(order["id"]), 404, "There is no such order.")
    problem(other.order("no-such-order"), 404, "There is no such order.")
    assert ok(other.orders()) == {"orders": []}
    assert ok(other.cart())["items"] == []
