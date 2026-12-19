"""The store tests every browser MCP suite runs, through its own server's tools:
the purchase all the suites make, then one store behavior per test. A suite
collects them with `from store_tests import *` in its tests/test_store.py.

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
MUG = ("mug", "Wait For It Mug")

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
        with allure.step("Open the store with an empty cart"):
            catalog = await CatalogPage(browser).open(base_url)
        with allure.step("Open the Logo Tee"):
            product = await catalog.open_product(tee["product"], tee["title"])
        with allure.step("Choose size M and quantity 2, and add to the cart"):
            await product.add_to_cart(tee["size"], tee["quantity"])
        with allure.step("Go back to the catalog"):
            catalog = await product.back_to_catalog()
        with allure.step("Open the Wait For It Mug"):
            product = await catalog.open_product(mug["product"], mug["title"])
        with allure.step("Add one to the cart"):
            await product.add_to_cart(quantity=mug["quantity"])
        with allure.step("Open the cart and see 3 items"):
            cart = await product.view_cart()
            await cart.expect_cart_count(expected["cartCount"])
        with allure.step("Apply the code WELCOME10"):
            await cart.apply_code(order["code"])
            await cart.expect_code_message(expected["codeMessage"])
        with allure.step("Check out with standard delivery"):
            checkout = await cart.checkout()
            await checkout.choose_delivery(order["delivery"])
        with allure.step("Enter the delivery address"):
            await checkout.enter_address(order["address"])
        with allure.step("Pay with the approved test card"):
            review = await checkout.pay_with(order["card"])
        with allure.step("Check every line of the order summary"):
            await review.expect_summary(**expected["summary"])
        with allure.step("Place the order"):
            confirmation = await review.place_order()
        with allure.step("See the order confirmed and the cart empty"):
            await confirmation.expect_placed(expected["orderNumber"], expected["total"])
            await confirmation.expect_cart_count(0)
        with allure.step("Find the order in Orders"):
            await (await confirmation.open_orders()).expect_only(expected["orderNumber"])


async def test_search_finds_a_product_by_part_of_its_name(store, base_url):
    async with store() as browser:
        catalog = await CatalogPage(browser).open(base_url)
        await catalog.expect_result_count("13 items")
        await catalog.search("mug")
        await catalog.expect_result_count("1 item")
        await catalog.open_product(*MUG)


async def test_refused_code_says_why_and_takes_nothing_off(store, base_url):
    async with store() as browser:
        cart = await _cart_with_a_mug(browser, base_url)
        await cart.apply_code("EXPIRED20")
        await cart.expect_code_message("That code has expired.")
        await cart.expect_no_discount()


async def test_removing_the_last_item_asks_first(store, base_url):
    async with store() as browser:
        cart = await _cart_with_a_mug(browser, base_url)
        await cart.take_one_off(*MUG)
        await cart.expect_question("Remove Wait For It Mug?")
        await cart.answer("Cancel")
        await cart.expect_quantity("mug", 1)
        await cart.take_one_off(*MUG)
        await cart.answer("Remove")
        await cart.expect_empty()


async def test_address_form_says_what_is_missing(store, base_url):
    async with store() as browser:
        checkout = await (await _cart_with_a_mug(browser, base_url)).checkout()
        await checkout.choose_delivery("standard")
        await checkout.submit_address_with_only_zip("123")
        await checkout.expect_field_error("name", "Enter your name.")
        await checkout.expect_field_error("state", "Choose a state.")
        await checkout.expect_field_error("zip", "Enter a 5-digit ZIP code.")


async def test_declined_card_places_no_order(store, base_url):
    async with store() as browser:
        checkout = await (await _cart_with_a_mug(browser, base_url)).checkout()
        await checkout.choose_delivery("standard")
        await checkout.enter_address(PURCHASE["input"]["address"])
        review = await checkout.pay_with({**PURCHASE["input"]["card"], "number": "4000 0000 0000 0002"})
        await review.place_order()
        await review.expect_declined("Your card was declined.")
        await review.expect_cart_count(1)
        await (await review.open_orders()).expect_none()


async def _cart_with_a_mug(browser, base_url):
    product = await (await CatalogPage(browser).open(base_url)).open_product(*MUG)
    await product.add_to_cart()
    return await product.view_cart()
