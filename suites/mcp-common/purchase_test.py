"""The purchase every suite makes, as the browser MCP suites run it: through each
server's own tools. Its steps, inputs and expected texts come from
suites/common/purchase.json. A suite collects it in its tests/test_purchase.py.

`store` (each suite's conftest.py) opens the suite's server and browser for the
test and quits both when the block ends. It is an async-with in the test, not a
fixture that yields: the MCP SDK's stdio transport must be entered and left in
the same task."""

from __future__ import annotations

import json
import pathlib

import allure

from store_pages import CatalogPage

PURCHASE = json.loads((pathlib.Path(__file__).resolve().parents[1] / "common/purchase.json").read_text())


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
