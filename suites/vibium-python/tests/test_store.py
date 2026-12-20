"""One store behavior per test, short enough that a failure names its cause.
Every web suite runs these five and the purchase: their steps, inputs and
expected texts come from suites/common/store.json."""

import json
import pathlib

import allure

from pages.store import CatalogPage

pytestmark = [allure.epic("Morpho Market web store"), allure.feature("Store")]

COMMON = pathlib.Path(__file__).resolve().parents[2] / "common"
PURCHASE = json.loads((COMMON / "purchase.json").read_text())
STORE = json.loads((COMMON / "store.json").read_text())["tests"]
MUG = (PURCHASE["input"]["items"][1]["product"], PURCHASE["input"]["items"][1]["title"])


@allure.title(STORE["search"]["test"])
@allure.tag(STORE["search"]["tag"])
def test_search_finds_a_product_by_part_of_its_name(vibe, base_url):
    search = STORE["search"]
    with allure.step("Given the store is open and shows 13 items"):
        catalog = CatalogPage(vibe).open(base_url)
        catalog.expect_result_count(search["expected"]["all"])
    with allure.step("When mug is searched for"):
        catalog.search(search["input"]["query"])
    with allure.step("Then the catalog shows 1 item"):
        catalog.expect_result_count(search["expected"]["found"])
    with allure.step("And the Wait For It Mug can be opened"):
        catalog.open_product(*MUG)


@allure.title(STORE["refusedCode"]["test"])
@allure.tag(STORE["refusedCode"]["tag"])
def test_refused_code_says_why_and_takes_nothing_off(vibe, base_url):
    refused = STORE["refusedCode"]
    cart = _cart_with_a_mug(vibe, base_url)
    with allure.step("When the code EXPIRED20 is applied"):
        cart.apply_code(refused["input"]["code"])
    with allure.step("Then the store says the code has expired"):
        cart.expect_code_message(refused["expected"]["codeMessage"])
    with allure.step("And nothing is taken off"):
        cart.expect_no_discount()


@allure.title(STORE["removeLastItem"]["test"])
@allure.tag(STORE["removeLastItem"]["tag"])
def test_removing_the_last_item_asks_first(vibe, base_url):
    cart = _cart_with_a_mug(vibe, base_url)
    with allure.step("When the mug is taken off"):
        cart.take_one_off(MUG[0])
    with allure.step("Then the store asks before removing it"):
        cart.expect_question(STORE["removeLastItem"]["expected"]["question"])
    with allure.step("When the question is canceled"):
        cart.answer("Cancel")
    with allure.step("Then the cart still has one mug"):
        cart.expect_quantity(MUG[0], 1)
    with allure.step("When the mug is taken off again and that is confirmed"):
        cart.take_one_off(MUG[0])
        cart.answer("Remove")
    with allure.step("Then the cart is empty"):
        cart.expect_empty()


@allure.title(STORE["addressErrors"]["test"])
@allure.tag(STORE["addressErrors"]["tag"])
def test_address_form_says_what_is_missing(vibe, base_url):
    errors = STORE["addressErrors"]["expected"]
    cart = _cart_with_a_mug(vibe, base_url)
    checkout = _check_out(cart)
    with allure.step("When the address is submitted with only the ZIP 123"):
        checkout.submit_address_with_only_zip(STORE["addressErrors"]["input"]["zip"])
    with allure.step("Then the form says what is wrong with the name, the state and the ZIP"):
        checkout.expect_field_error("name", errors["name"])
        checkout.expect_field_error("state", errors["state"])
        checkout.expect_field_error("zip", errors["zip"])


@allure.title(STORE["declinedCard"]["test"])
@allure.tag(STORE["declinedCard"]["tag"])
def test_declined_card_places_no_order(vibe, base_url):
    declined, order = STORE["declinedCard"], PURCHASE["input"]
    cart = _cart_with_a_mug(vibe, base_url)
    checkout = _check_out(cart)
    with allure.step("And the delivery address is entered"):
        checkout.enter_address(order["address"])
    with allure.step("And the declined test card is entered"):
        review = checkout.pay_with({**order["card"], "number": declined["input"]["cardNumber"]})
    with allure.step("When the order is placed"):
        review.place_order()
    with allure.step("Then the card is declined and the mug is still in the cart"):
        review.expect_declined(declined["expected"]["paymentError"])
        review.expect_cart_count(1)
    with allure.step("And no order is listed in Orders"):
        review.open_orders().expect_none()


def _cart_with_a_mug(vibe, base_url):
    with allure.step("Given the cart is open with one mug in it"):
        product = CatalogPage(vibe).open(base_url).open_product(*MUG)
        product.add_to_cart()
        return product.view_cart()


def _check_out(cart):
    with allure.step("And standard delivery is chosen at checkout"):
        checkout = cart.checkout()
        checkout.choose_delivery(PURCHASE["input"]["delivery"])
        return checkout
