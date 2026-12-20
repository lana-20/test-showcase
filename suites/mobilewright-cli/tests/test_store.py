"""One store behavior per test, short enough that a failure names its cause. The
steps, inputs and expected texts come from suites/common/store.json."""

import json
import pathlib

import allure

from screens.morphomarket import CatalogScreen

pytestmark = [allure.epic("Mobilewright CLI"), allure.feature("Morpho Market: store")]

COMMON = pathlib.Path(__file__).resolve().parents[2] / "common"
PURCHASE = json.loads((COMMON / "purchase.json").read_text())
STORE = json.loads((COMMON / "store.json").read_text())["tests"]
MUG = PURCHASE["input"]["items"][1]["product"]


@allure.title(STORE["belowTheFold"]["test"])
@allure.tag(STORE["belowTheFold"]["tag"])
def test_a_product_below_the_fold_is_scrolled_to(mobilewright):
    fold = STORE["belowTheFold"]
    with allure.step("Given the store is open with an empty cart"):
        catalog = CatalogScreen(mobilewright).launch_fresh()
    with allure.step("When the CHALLENGES Sticker Pack is opened from below the fold"):
        product = catalog.open_product(fold["input"]["product"])
    with allure.step("Then its page shows its name"):
        product.expect_title(fold["expected"]["title"])


@allure.title(STORE["refusedCode"]["test"])
@allure.tag(STORE["refusedCode"]["tag"])
def test_refused_code_says_why_and_takes_nothing_off(mobilewright):
    refused = STORE["refusedCode"]
    cart = _cart_with_a_mug(mobilewright)
    with allure.step("When the code EXPIRED20 is applied"):
        cart.apply_code(refused["input"]["code"])
    with allure.step("Then the store says the code has expired"):
        cart.expect_code_message(refused["expected"]["codeMessage"])
    with allure.step("And nothing is taken off"):
        cart.expect_no_discount()


@allure.title(STORE["removeLastItem"]["test"])
@allure.tag(STORE["removeLastItem"]["tag"])
def test_removing_the_last_item_asks_first(mobilewright):
    cart = _cart_with_a_mug(mobilewright)
    with allure.step("When the mug is taken off"):
        cart.take_one_off(MUG)
    with allure.step("Then the store asks before removing it"):
        cart.expect_question(STORE["removeLastItem"]["expected"]["question"])
    with allure.step("When the question is canceled"):
        cart.answer("Cancel")
    with allure.step("Then the cart still has one mug"):
        cart.expect_quantity(MUG, 1)
    with allure.step("When the mug is taken off again and that is confirmed"):
        cart.take_one_off(MUG)
        cart.answer("Remove")
    with allure.step("Then the cart is empty"):
        cart.expect_empty()


@allure.title(STORE["addressErrors"]["test"])
@allure.tag(STORE["addressErrors"]["tag"])
def test_address_form_says_what_is_missing(mobilewright):
    errors = STORE["addressErrors"]["expected"]
    cart = _cart_with_a_mug(mobilewright)
    with allure.step("And standard delivery is chosen at checkout"):
        checkout = cart.checkout()
        checkout.choose_delivery(PURCHASE["input"]["delivery"])
    with allure.step("When the address is submitted with only the ZIP 123"):
        checkout.submit_address_with_only_zip(STORE["addressErrors"]["input"]["zip"])
    with allure.step("Then the form says what is wrong with the name, the state and the ZIP"):
        checkout.expect_field_error("name", errors["name"])
        checkout.expect_field_error("state", errors["state"])
        checkout.expect_field_error("zip", errors["zip"])


def _cart_with_a_mug(mobilewright):
    with allure.step("Given the cart is open with one mug in it"):
        return CatalogScreen(mobilewright).launch_fresh().open_product(MUG).add_to_cart().view_cart()
