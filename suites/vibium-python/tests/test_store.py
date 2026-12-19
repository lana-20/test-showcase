"""One store behavior per test, short enough that a failure names its cause.
Every web suite runs these five and the purchase."""

import json
import pathlib

import allure

from pages.store import CatalogPage

pytestmark = [allure.epic("Morpho Market web store"), allure.feature("Store")]

PURCHASE = json.loads((pathlib.Path(__file__).resolve().parents[2] / "common/purchase.json").read_text())
MUG = ("mug", "Wait For It Mug")


def test_search_finds_a_product_by_part_of_its_name(vibe, base_url):
    catalog = CatalogPage(vibe).open(base_url)
    catalog.expect_result_count("13 items")
    catalog.search("mug")
    catalog.expect_result_count("1 item")
    catalog.open_product(*MUG)


def test_refused_code_says_why_and_takes_nothing_off(vibe, base_url):
    cart = _cart_with_a_mug(vibe, base_url)
    cart.apply_code("EXPIRED20")
    cart.expect_code_message("That code has expired.")
    cart.expect_no_discount()


def test_removing_the_last_item_asks_first(vibe, base_url):
    cart = _cart_with_a_mug(vibe, base_url)
    cart.take_one_off("mug")
    cart.expect_question("Remove Wait For It Mug?")
    cart.answer("Cancel")
    cart.expect_quantity("mug", 1)
    cart.take_one_off("mug")
    cart.answer("Remove")
    cart.expect_empty()


def test_address_form_says_what_is_missing(vibe, base_url):
    checkout = _cart_with_a_mug(vibe, base_url).checkout()
    checkout.choose_delivery("standard")
    checkout.submit_address_with_only_zip("123")
    checkout.expect_field_error("name", "Enter your name.")
    checkout.expect_field_error("state", "Choose a state.")
    checkout.expect_field_error("zip", "Enter a 5-digit ZIP code.")


def test_declined_card_places_no_order(vibe, base_url):
    checkout = _cart_with_a_mug(vibe, base_url).checkout()
    checkout.choose_delivery("standard")
    checkout.enter_address(PURCHASE["input"]["address"])
    review = checkout.pay_with({**PURCHASE["input"]["card"], "number": "4000 0000 0000 0002"})
    review.place_order()
    review.expect_declined("Your card was declined.")
    review.expect_cart_count(1)
    review.open_orders().expect_none()


def _cart_with_a_mug(vibe, base_url):
    product = CatalogPage(vibe).open(base_url).open_product(*MUG)
    product.add_to_cart()
    return product.view_cart()
