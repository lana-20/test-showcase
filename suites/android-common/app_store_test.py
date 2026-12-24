"""What a shopper meets around the purchase, in the Android app: the tests every
Android client and CLI suite runs beside it. Their names, steps, inputs and expected
texts come from suites/common/store-cases.json. A suite collects them in its
tests/test_store.py, and does each action through its own screen objects.

`catalog` (each suite's conftest.py) is the store's catalog, not yet launched, in the
test's own session.
"""

from __future__ import annotations

import json
import pathlib

import allure

COMMON = pathlib.Path(__file__).resolve().parents[1] / "common"
PURCHASE = json.loads((COMMON / "purchase.json").read_text())
STORE = json.loads((COMMON / "store-cases.json").read_text())
INPUT, EXPECTED = STORE["input"], STORE["expected"]
ITEM = INPUT["item"]
ORDER = PURCHASE["input"]


def case(key: str):
    """Names and tags a test as store-cases.json does."""
    return lambda test: allure.title(STORE["tests"][key]["test"])(allure.tag(STORE["tag"])(test))


def open_mug(catalog):
    product = catalog.open_product(ITEM["product"])
    product.expect_title(ITEM["title"])
    return product


def add_mug(catalog):
    """Adds one mug, from the catalog, and opens the cart."""
    product = open_mug(catalog)
    product.add_to_cart()
    cart = product.view_cart()
    cart.expect_cart_count(1)
    return cart


def check_out(cart, card: dict):
    checkout = cart.checkout()
    checkout.choose_delivery(ORDER["delivery"])
    checkout.enter_address(ORDER["address"])
    return checkout.pay_with(card)


@case("unknownCode")
def test_an_unknown_discount_code_says_it_is_not_valid(catalog):
    with allure.step("Given a mug is in the cart"):
        cart = add_mug(catalog.launch_fresh())
    with allure.step("When the code WELCOME99 is applied"):
        cart.apply_code(INPUT["unknownCode"])
    with allure.step("Then the store says the code isn't valid"):
        cart.expect_code_message(EXPECTED["unknownCode"])
    with allure.step("And the total stays the same"):
        cart.expect_total(EXPECTED["itemTotal"])


@case("declinedCard")
def test_a_declined_card_says_so_and_keeps_the_cart(catalog):
    with allure.step("Given a mug is in the cart"):
        cart = add_mug(catalog.launch_fresh())
    with allure.step("And checkout is filled in with a card that is declined"):
        review = check_out(cart, INPUT["declinedCard"])
    with allure.step("When the order is placed"):
        review.place_order()
    with allure.step("Then the store says the card was declined"):
        review.expect_payment_error(EXPECTED["declined"])
    with allure.step("And the mug is still in the cart"):
        cart = review.view_cart()
        cart.expect_quantity(ITEM["product"], 1)


@case("quantityLimit")
def test_the_quantity_stops_at_10(catalog):
    with allure.step("Given the mug is open"):
        product = open_mug(catalog.launch_fresh())
    with allure.step("When its quantity is raised to 10"):
        product.raise_quantity(INPUT["maxQuantity"])
    with allure.step("Then it can't be raised further"):
        product.expect_no_more()
    with allure.step("When 10 are added to the cart"):
        product.add()
    with allure.step("Then the cart shows 10 items"):
        cart = product.view_cart()
        cart.expect_cart_count(INPUT["maxQuantity"])
    with allure.step("And the cart can't raise it further"):
        cart.expect_no_more(ITEM["product"])


@case("lastItemRemoved")
def test_removing_the_last_item_empties_the_cart(catalog):
    with allure.step("Given a mug is in the cart"):
        cart = add_mug(catalog.launch_fresh())
    with allure.step("When the mug is removed"):
        cart.remove_last(ITEM["product"])
    with allure.step("Then the cart says it is empty"):
        cart.expect_empty(EXPECTED["emptyCart"])
        cart.expect_cart_count(0)


@case("codeUsedOnce")
def test_a_one_time_code_is_refused_on_a_second_order(catalog):
    with allure.step("Given an order was placed with the code WELCOME10"):
        cart = add_mug(catalog.launch_fresh())
        cart.apply_code(INPUT["onceCode"])
        cart.expect_code_message(PURCHASE["expected"]["codeMessage"])
        confirmation = check_out(cart, ORDER["card"]).place_order()
        confirmation.expect_number(PURCHASE["expected"]["orderNumber"])
    with allure.step("And another mug is in the cart"):
        cart = add_mug(confirmation.keep_shopping())
    with allure.step("When the code WELCOME10 is applied"):
        cart.apply_code(INPUT["onceCode"])
    with allure.step("Then the store says the code was already used"):
        cart.expect_code_message(EXPECTED["usedCode"])
