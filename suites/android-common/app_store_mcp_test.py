"""What a shopper meets around the purchase, in the Android app: the tests every
Android MCP suite runs beside it. Their names, steps, inputs and expected
texts come from suites/common/store-cases.json. A suite collects them in its
tests/test_store.py, and does each action through its own screen objects.

`store` (each suite's conftest.py) opens the suite's server and session for the test,
gives the catalog, not yet launched, and quits both when the block ends. It is an
async-with in the test for the reason purchase_test.py (suites/mcp-common) gives.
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


async def open_mug(catalog):
    product = await catalog.open_product(ITEM["product"])
    await product.expect_title(ITEM["title"])
    return product


async def add_mug(catalog):
    """Adds one mug, from the catalog, and opens the cart."""
    product = await open_mug(catalog)
    await product.add_to_cart()
    cart = await product.view_cart()
    await cart.expect_cart_count(1)
    return cart


async def check_out(cart, card: dict):
    checkout = await cart.checkout()
    await checkout.choose_delivery(ORDER["delivery"])
    await checkout.enter_address(ORDER["address"])
    return await checkout.pay_with(card)


@case("unknownCode")
async def test_an_unknown_discount_code_says_it_is_not_valid(store):
    async with store() as catalog:
        with allure.step("Given a mug is in the cart"):
            cart = await add_mug(await catalog.launch_fresh())
        with allure.step("When the code WELCOME99 is applied"):
            await cart.apply_code(INPUT["unknownCode"])
        with allure.step("Then the store says the code isn't valid"):
            await cart.expect_code_message(EXPECTED["unknownCode"])
        with allure.step("And the total stays the same"):
            await cart.expect_total(EXPECTED["itemTotal"])


@case("declinedCard")
async def test_a_declined_card_says_so_and_keeps_the_cart(store):
    async with store() as catalog:
        with allure.step("Given a mug is in the cart"):
            cart = await add_mug(await catalog.launch_fresh())
        with allure.step("And checkout is filled in with a card that is declined"):
            review = await check_out(cart, INPUT["declinedCard"])
        with allure.step("When the order is placed"):
            await review.place_order()
        with allure.step("Then the store says the card was declined"):
            await review.expect_payment_error(EXPECTED["declined"])
        with allure.step("And the mug is still in the cart"):
            cart = await review.view_cart()
            await cart.expect_quantity(ITEM["product"], 1)


@case("quantityLimit")
async def test_the_quantity_stops_at_10(store):
    async with store() as catalog:
        with allure.step("Given the mug is open"):
            product = await open_mug(await catalog.launch_fresh())
        with allure.step("When its quantity is raised to 10"):
            await product.raise_quantity(INPUT["maxQuantity"])
        with allure.step("Then it can't be raised further"):
            await product.expect_no_more()
        with allure.step("When 10 are added to the cart"):
            await product.add()
        with allure.step("Then the cart shows 10 items"):
            cart = await product.view_cart()
            await cart.expect_cart_count(INPUT["maxQuantity"])
        with allure.step("And the cart can't raise it further"):
            await cart.expect_no_more(ITEM["product"])


@case("lastItemRemoved")
async def test_removing_the_last_item_empties_the_cart(store):
    async with store() as catalog:
        with allure.step("Given a mug is in the cart"):
            cart = await add_mug(await catalog.launch_fresh())
        with allure.step("When the mug is removed"):
            await cart.remove_last(ITEM["product"])
        with allure.step("Then the cart says it is empty"):
            await cart.expect_empty(EXPECTED["emptyCart"])
            await cart.expect_cart_count(0)


@case("codeUsedOnce")
async def test_a_one_time_code_is_refused_on_a_second_order(store):
    async with store() as catalog:
        with allure.step("Given an order was placed with the code WELCOME10"):
            cart = await add_mug(await catalog.launch_fresh())
            await cart.apply_code(INPUT["onceCode"])
            await cart.expect_code_message(PURCHASE["expected"]["codeMessage"])
            confirmation = await (await check_out(cart, ORDER["card"])).place_order()
            await confirmation.expect_number(PURCHASE["expected"]["orderNumber"])
        with allure.step("And another mug is in the cart"):
            cart = await add_mug(await confirmation.keep_shopping())
        with allure.step("When the code WELCOME10 is applied"):
            await cart.apply_code(INPUT["onceCode"])
        with allure.step("Then the store says the code was already used"):
            await cart.expect_code_message(EXPECTED["usedCode"])
