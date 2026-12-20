"""The purchase, end to end, and the two other ways a payment can go. The first
test is the one every suite runs: its steps, inputs and expected texts
come from suites/common/purchase.json."""

import json
import pathlib

import allure

from screens.morphomarket import DECLINED, SLOW, Address, Card, CatalogScreen

pytestmark = [allure.epic("Mobium on Android"), allure.feature("Morpho Market: purchase")]

PURCHASE = json.loads((pathlib.Path(__file__).resolve().parents[2] / "common/purchase.json").read_text())
ADDRESS = Address(**PURCHASE["input"]["address"])


@allure.tag(PURCHASE["tag"])
@allure.title(PURCHASE["test"])
def test_two_tees_and_a_mug_are_bought_with_a_discount_code(device):
    order, expected = PURCHASE["input"], PURCHASE["expected"]
    tee, mug = order["items"]

    with allure.step("Given the store is open with an empty cart"):
        catalog = CatalogScreen(device).launch_fresh()
    with allure.step("When the Logo Tee is opened"):
        product = catalog.open_product(tee["product"])
        product.expect_title(tee["title"])
    with allure.step("And 2 in size M are added to the cart"):
        product.add_to_cart(size=tee["size"], quantity=tee["quantity"])
    with allure.step("And the catalog is opened again"):
        catalog = product.back_to_catalog()
    with allure.step("And the Wait For It Mug is opened"):
        product = catalog.open_product(mug["product"])
        product.expect_title(mug["title"])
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
        checkout.enter_address(ADDRESS)
    with allure.step("And the approved test card is entered"):
        review = checkout.pay_with(Card(**order["card"]))
    with allure.step("Then every line of the order summary is right"):
        review.expect_summary(**expected["summary"])
    with allure.step("When the order is placed"):
        confirmation = review.place_order()
    with allure.step("Then the order is confirmed and the cart is empty"):
        confirmation.expect_placed(expected["orderNumber"], expected["total"])
        confirmation.expect_cart_count(0)
    with allure.step("And the order is listed in Orders"):
        confirmation.open_orders().expect_only(expected["orderNumber"])


def pay_for_a_mug_at_pickup(catalog, number: str):
    """The shortest way to the review screen: one mug, picked up at the store."""
    checkout = catalog.open_product("mug").add_to_cart().view_cart().checkout()
    checkout.choose_delivery("pickup")
    checkout.enter_pickup_contact(ADDRESS.name, ADDRESS.email)
    return checkout.pay_with(Card(number=number, name=ADDRESS.name))


def test_declined_card_places_no_order(catalog):
    review = pay_for_a_mug_at_pickup(catalog, DECLINED)
    review.place_order()
    review.expect_payment_error("Your card was declined.")
    review.expect_cart_count(1)
    review.open_orders().expect_none()


def test_slow_payment_is_waited_for(catalog):
    placed = pay_for_a_mug_at_pickup(catalog, SLOW).place_order()
    placed.expect_placed("MS-000001", total="$17.16")
    placed.open_orders().expect_only("MS-000001")
