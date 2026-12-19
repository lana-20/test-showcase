"""One store behavior per test, short enough that a failure names its cause."""

import allure

pytestmark = [allure.epic("Mobilewright CLI"), allure.feature("Morpho Market: store")]


def test_a_product_below_the_fold_is_scrolled_to(catalog):
    catalog.open_product("stickers").expect_title("CHALLENGES Sticker Pack")


def test_refused_code_says_why_and_takes_nothing_off(catalog):
    cart = catalog.open_product("mug").add_to_cart().view_cart()
    cart.apply_code("EXPIRED20")
    cart.expect_code_message("That code has expired.")
    cart.expect_no_discount()


def test_removing_the_last_item_asks_first(catalog):
    cart = catalog.open_product("mug").add_to_cart().view_cart()
    cart.take_one_off("mug")
    cart.expect_question("Remove Wait For It Mug?")
    cart.answer("Cancel")
    cart.expect_quantity("mug", 1)
    cart.take_one_off("mug")
    cart.answer("Remove")
    cart.expect_empty()


def test_address_form_says_what_is_missing(catalog):
    checkout = catalog.open_product("mug").add_to_cart().view_cart().checkout()
    checkout.choose_delivery("standard")
    checkout.submit_address_with_only_zip("123")
    checkout.expect_field_error("name", "Enter your name.")
    checkout.expect_field_error("state", "Choose a state.")
    checkout.expect_field_error("zip", "Enter a 5-digit ZIP code.")
