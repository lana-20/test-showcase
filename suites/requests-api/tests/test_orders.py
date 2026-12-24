"""Paying: declined and wrong cards, and an order that is sent twice."""

import uuid
from concurrent.futures import ThreadPoolExecutor

import allure
import pytest

from answers import INVALID, ok, problem, shows
from store_api import ADDRESS, CARD, CASES

NO_DELIVERY = "Choose a delivery method and address first."


@pytest.mark.parametrize("case", CASES["declinedCards"], ids=lambda c: c["why"])
def test_declined_card(ready_to_pay, case):
    allure.dynamic.title(f"a card refused with \"{case['why']}\" places no order and keeps the cart")
    api, key = ready_to_pay, str(uuid.uuid4())
    before = ok(api.cart())
    problem(api.place_order({**CARD, "number": case["number"]}, key), 402, case["why"])
    assert ok(api.orders()) == {"orders": []}
    assert ok(api.cart()) == before
    ok(api.place_order(CARD, key), 201)  # the key wasn't spent


@pytest.mark.parametrize("case", CASES["invalidCards"], ids=lambda c: c["what"])
def test_invalid_card(ready_to_pay, case):
    allure.dynamic.title(f"a card with {case['what']} is refused")
    problem(ready_to_pay.place_order({**CARD, **case["change"]}), 422, INVALID, case["errors"])
    assert ok(ready_to_pay.orders()) == {"orders": []}


@allure.title("an order needs items, then delivery")
def test_order_needs(api):
    problem(api.place_order(CARD), 409, "The cart is empty.")
    ok(api.add(product="mug", quantity=1), 201)
    problem(api.place_order(CARD), 409, NO_DELIVERY)


@allure.title("delivery chosen for a gift card doesn't cover a mug added later")
def test_gift_card_delivery(api):
    ok(api.add(product="giftcard", variant="25", quantity=1, recipientEmail="grace@example.com"), 201)
    ok(api.deliver(None, {"name": ADDRESS["name"], "email": ADDRESS["email"]}))
    ok(api.add(product="mug", quantity=1), 201)
    shows(ok(api.cart()), delivery=None, amounts=None)
    problem(api.place_order(CARD), 409, NO_DELIVERY)


@allure.title("an order sent again is placed once")
def test_sent_again(ready_to_pay):
    key = str(uuid.uuid4())
    first = ok(ready_to_pay.place_order(CARD, key), 201)
    again = ready_to_pay.place_order(CARD, key)
    assert ok(again, 201) == first
    assert again.headers["idempotency-replayed"] == "true"
    assert len(ok(ready_to_pay.orders())["orders"]) == 1


@allure.title("an order sent five times at once is placed once")
def test_sent_at_once(ready_to_pay):
    key = str(uuid.uuid4())
    with ThreadPoolExecutor(5) as pool:
        responses = list(pool.map(lambda _: ready_to_pay.place_order(CARD, key), range(5)))
    assert len({ok(r, 201)["id"] for r in responses}) == 1
    assert len(ok(ready_to_pay.orders())["orders"]) == 1


@allure.title("a key can't be used for a different order")
def test_key_reused(ready_to_pay):
    key = str(uuid.uuid4())
    ok(ready_to_pay.place_order(CARD, key), 201)
    problem(ready_to_pay.place_order({**CARD, "name": "Grace Hopper"}, key), 422, "That Idempotency-Key was used for a different order.")


@allure.title("an order needs an Idempotency-Key")
def test_no_key(ready_to_pay):
    problem(ready_to_pay.send("POST", "orders", json={"card": CARD}), 400, "Send an Idempotency-Key header.")


@allure.title("WELCOME10 works for one order, and order numbers count up")
def test_code_for_one_order(api):
    for code, number in (("WELCOME10", "MS-000001"), ("SHIPFREE", "MS-000002")):
        ok(api.add(product="mug", quantity=1), 201)
        ok(api.apply_code(code))
        ok(api.deliver("standard", ADDRESS))
        assert ok(api.place_order(CARD), 201)["number"] == number
    ok(api.add(product="mug", quantity=1), 201)
    problem(api.apply_code("WELCOME10"), 422, INVALID, {"code": "That code has already been used."})
    assert [o["number"] for o in ok(api.orders())["orders"]] == ["MS-000002", "MS-000001"]  # newest first
