"""The store tests every browser MCP suite runs, through its own server's tools:
the purchase all the suites make, then one store behavior per test. The steps,
inputs and expected texts come from suites/common. A suite collects them with `from store_tests import *` in its tests/test_store.py.

`store` (each suite's conftest.py) opens the suite's server and browser for one
test, with the store's catalog shown, and quits both when the block ends. It is
an async-with in the test, not a fixture that yields: the MCP SDK's stdio
transport must be entered and left in the same task."""

from __future__ import annotations

import json
import pathlib

import allure

from store_pages import CatalogPage

PURCHASE = json.loads((pathlib.Path(__file__).resolve().parents[1] / "common/purchase.json").read_text())
STORE = json.loads((pathlib.Path(__file__).resolve().parents[1] / "common/store.json").read_text())["tests"]
MUG = (PURCHASE["input"]["items"][1]["product"], PURCHASE["input"]["items"][1]["title"])

__all__ = [
    "test_two_tees_and_a_mug_are_bought_with_a_discount_code", "test_search_finds_a_product_by_part_of_its_name",
    "test_refused_code_says_why_and_takes_nothing_off", "test_removing_the_last_item_asks_first",
    "test_address_form_says_what_is_missing", "test_declined_card_places_no_order",
]


@allure.title(PURCHASE["test"])
@allure.tag(PURCHASE["tag"])
async def test_two_tees_and_a_mug_are_bought_with_a_discount_code(store, base_url):
    order, expected = PURCHASE["input"], PURCHASE["expected"]
    tee, mug = order["items"]
    async with store() as browser:
        with allure.step("Given the store is open with an empty cart"):
            catalog = await CatalogPage(browser).open(base_url)
        with allure.step("When the Logo Tee is opened"):
            product = await catalog.open_product(tee["product"], tee["title"])
        with allure.step("And 2 in size M are added to the cart"):
            await product.add_to_cart(tee["size"], tee["quantity"])
        with allure.step("And the catalog is opened again"):
            catalog = await product.back_to_catalog()
        with allure.step("And the Wait For It Mug is opened"):
            product = await catalog.open_product(mug["product"], mug["title"])
        with allure.step("And 1 is added to the cart"):
            await product.add_to_cart(quantity=mug["quantity"])
        with allure.step("Then the cart shows 3 items"):
            cart = await product.view_cart()
            await cart.expect_cart_count(expected["cartCount"])
        with allure.step("When the code WELCOME10 is applied"):
            await cart.apply_code(order["code"])
            await cart.expect_code_message(expected["codeMessage"])
        with allure.step("And standard delivery is chosen at checkout"):
            checkout = await cart.checkout()
            await checkout.choose_delivery(order["delivery"])
        with allure.step("And the delivery address is entered"):
            await checkout.enter_address(order["address"])
        with allure.step("And the approved test card is entered"):
            review = await checkout.pay_with(order["card"])
        with allure.step("Then every line of the order summary is right"):
            await review.expect_summary(**expected["summary"])
        with allure.step("When the order is placed"):
            confirmation = await review.place_order()
        with allure.step("Then the order is confirmed and the cart is empty"):
            await confirmation.expect_placed(expected["orderNumber"], expected["total"])
            await confirmation.expect_cart_count(0)
        with allure.step("And the order is listed in Orders"):
            await (await confirmation.open_orders()).expect_only(expected["orderNumber"])


@allure.title(STORE["search"]["test"])
@allure.tag(STORE["search"]["tag"])
async def test_search_finds_a_product_by_part_of_its_name(store, base_url):
    async with store() as browser:
        search = STORE["search"]
        with allure.step("Given the store is open and shows 13 items"):
            catalog = await CatalogPage(browser).open(base_url)
            await catalog.expect_result_count(search["expected"]["all"])
        with allure.step("When mug is searched for"):
            await catalog.search(search["input"]["query"])
        with allure.step("Then the catalog shows 1 item"):
            await catalog.expect_result_count(search["expected"]["found"])
        with allure.step("And the Wait For It Mug can be opened"):
            await catalog.open_product(*MUG)


@allure.title(STORE["refusedCode"]["test"])
@allure.tag(STORE["refusedCode"]["tag"])
async def test_refused_code_says_why_and_takes_nothing_off(store, base_url):
    async with store() as browser:
        refused = STORE["refusedCode"]
        cart = await _cart_with_a_mug(browser, base_url)
        with allure.step("When the code EXPIRED20 is applied"):
            await cart.apply_code(refused["input"]["code"])
        with allure.step("Then the store says the code has expired"):
            await cart.expect_code_message(refused["expected"]["codeMessage"])
        with allure.step("And nothing is taken off"):
            await cart.expect_no_discount()


@allure.title(STORE["removeLastItem"]["test"])
@allure.tag(STORE["removeLastItem"]["tag"])
async def test_removing_the_last_item_asks_first(store, base_url):
    async with store() as browser:
        cart = await _cart_with_a_mug(browser, base_url)
        with allure.step("When the mug is taken off"):
            await cart.take_one_off(*MUG)
        with allure.step("Then the store asks before removing it"):
            await cart.expect_question(STORE["removeLastItem"]["expected"]["question"])
        with allure.step("When the question is canceled"):
            await cart.answer("Cancel")
        with allure.step("Then the cart still has one mug"):
            await cart.expect_quantity(MUG[0], 1)
        with allure.step("When the mug is taken off again and that is confirmed"):
            await cart.take_one_off(*MUG)
            await cart.answer("Remove")
        with allure.step("Then the cart is empty"):
            await cart.expect_empty()


@allure.title(STORE["addressErrors"]["test"])
@allure.tag(STORE["addressErrors"]["tag"])
async def test_address_form_says_what_is_missing(store, base_url):
    async with store() as browser:
        errors = STORE["addressErrors"]["expected"]
        cart = await _cart_with_a_mug(browser, base_url)
        checkout = await _check_out(cart)
        with allure.step("When the address is submitted with only the ZIP 123"):
            await checkout.submit_address_with_only_zip(STORE["addressErrors"]["input"]["zip"])
        with allure.step("Then the form says what is wrong with the name, the state and the ZIP"):
            await checkout.expect_field_error("name", errors["name"])
            await checkout.expect_field_error("state", errors["state"])
            await checkout.expect_field_error("zip", errors["zip"])


@allure.title(STORE["declinedCard"]["test"])
@allure.tag(STORE["declinedCard"]["tag"])
async def test_declined_card_places_no_order(store, base_url):
    async with store() as browser:
        declined, order = STORE["declinedCard"], PURCHASE["input"]
        cart = await _cart_with_a_mug(browser, base_url)
        checkout = await _check_out(cart)
        with allure.step("And the delivery address is entered"):
            await checkout.enter_address(order["address"])
        with allure.step("And the declined test card is entered"):
            review = await checkout.pay_with({**order["card"], "number": declined["input"]["cardNumber"]})
        with allure.step("When the order is placed"):
            await review.place_order()
        with allure.step("Then the card is declined and the mug is still in the cart"):
            await review.expect_declined(declined["expected"]["paymentError"])
            await review.expect_cart_count(1)
        with allure.step("And no order is listed in Orders"):
            await (await review.open_orders()).expect_none()


async def _cart_with_a_mug(browser, base_url):
    with allure.step("Given the cart is open with one mug in it"):
        product = await (await CatalogPage(browser).open(base_url)).open_product(*MUG)
        await product.add_to_cart()
        return await product.view_cart()


async def _check_out(cart):
    with allure.step("And standard delivery is chosen at checkout"):
        checkout = await cart.checkout()
        await checkout.choose_delivery(PURCHASE["input"]["delivery"])
        return checkout
