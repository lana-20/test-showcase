"""The purchase, end to end. Every suite runs this test: its steps, inputs and
expected texts come from suites/common/purchase.json."""

import json
import pathlib

import allure

from pages.store import CatalogPage

pytestmark = [allure.epic("Morpho Market web store"), allure.feature("Purchase")]

PURCHASE = json.loads((pathlib.Path(__file__).resolve().parents[2] / "common/purchase.json").read_text())


@allure.title(PURCHASE["test"])
@allure.tag(PURCHASE["tag"])
def test_two_tees_and_a_mug_are_bought_with_a_discount_code(vibe, base_url):
    order, expected = PURCHASE["input"], PURCHASE["expected"]
    tee, mug = order["items"]
    with allure.step("Given the store is open with an empty cart"):
        catalog = CatalogPage(vibe).open(base_url)
    with allure.step("When the Logo Tee is opened"):
        product = catalog.open_product(tee["product"], tee["title"])
    with allure.step("And 2 in size M are added to the cart"):
        product.add_to_cart(tee["size"], tee["quantity"])
    with allure.step("And the catalog is opened again"):
        catalog = product.back_to_catalog()
    with allure.step("And the Wait For It Mug is opened"):
        product = catalog.open_product(mug["product"], mug["title"])
    with allure.step("And 1 is added to the cart"):
        product.add_to_cart(quantity=mug["quantity"])
    with allure.step("Then the cart shows 3 items"):
        cart = product.view_cart()
        cart.expect_cart_count(expected["cartCount"])
    with allure.step("When the code WELCOME10 is applied"):
        cart.apply_code(order["code"])
        cart.expect_code_message(expected["codeMessage"])
    with allure.step("And standard delivery is chosen at checkout"):
        checkout = cart.checkout()
        checkout.choose_delivery(order["delivery"])
    with allure.step("And the delivery address is entered"):
        checkout.enter_address(order["address"])
    with allure.step("And the approved test card is entered"):
        review = checkout.pay_with(order["card"])
    with allure.step("Then every line of the order summary is right"):
        review.expect_summary(**expected["summary"])
    with allure.step("When the order is placed"):
        confirmation = review.place_order()
    with allure.step("Then the order is confirmed and the cart is empty"):
        confirmation.expect_placed(expected["orderNumber"], expected["total"])
        confirmation.expect_cart_count(0)
    with allure.step("And the order is listed in Orders"):
        confirmation.open_orders().expect_only(expected["orderNumber"])
