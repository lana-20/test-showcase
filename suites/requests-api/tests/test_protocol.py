"""Requests that are wrong before the store's rules come into it."""

import allure

from answers import problem

JSON_TYPE = {"Content-Type": "application/json"}


@allure.title("a body that isn't a JSON object is refused")
def test_not_an_object(api):
    problem(api.send("POST", "cart/items", JSON_TYPE, data="{oops"), 400, "The body isn't valid JSON.")
    problem(api.send("POST", "cart/items", JSON_TYPE, data="[1]"), 400, "The body must be a JSON object.")


@allure.title("a body that isn't sent as JSON is refused")
def test_not_json(api):
    response = api.send("POST", "cart/items", {"Content-Type": "text/plain"}, data='{"product":"mug","quantity":1}')
    problem(response, 415, "Send the body as application/json.")


@allure.title("a body over 64 KB is refused")
def test_too_large(api):
    problem(api.add(product="x" * 70_000), 413, "Send at most 65536 bytes.")


@allure.title("a wrong method is told the right ones")
def test_wrong_method(guest):
    response = guest.send("DELETE", "products")
    problem(response, 405, "Use GET.")
    assert response.headers["allow"] == "GET"


@allure.title("an unknown address is not found")
def test_unknown_address(guest):
    problem(guest.send("GET", "coupons"), 404, "There is nothing at this address.")


@allure.title("an answer is never cached")
def test_not_cached(api):
    assert api.cart().headers["cache-control"] == "no-store"
