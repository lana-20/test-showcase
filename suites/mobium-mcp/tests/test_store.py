"""One store behavior per test, through Mobium MCP tool calls, as an agent would
make them. Screen objects (screens/morphomarket.py) own every locator and tool
call. Each test starts and quits its own server and Mobium session. The
steps, inputs and expected texts come from suites/common/store.json."""

import json
import pathlib

import allure

from mobium_mcp import mobium_mcp
from screens.morphomarket import CatalogScreen

pytestmark = [allure.epic("Mobium MCP server"), allure.feature("Morpho Market: store")]

COMMON = pathlib.Path(__file__).resolve().parents[2] / "common"
PURCHASE = json.loads((COMMON / "purchase.json").read_text())
STORE = json.loads((COMMON / "store.json").read_text())["tests"]
MUG = PURCHASE["input"]["items"][1]["product"]


@allure.title(STORE["belowTheFold"]["test"])
@allure.tag(STORE["belowTheFold"]["tag"])
async def test_a_product_below_the_fold_is_scrolled_to():
    async with mobium_mcp() as mcp:
        fold = STORE["belowTheFold"]
        with allure.step("Given the store is open with an empty cart"):
            catalog = await CatalogScreen(mcp).launch_fresh()
        with allure.step("When the CHALLENGES Sticker Pack is opened from below the fold"):
            product = await catalog.open_product(fold["input"]["product"])
        with allure.step("Then its page shows its name"):
            await product.expect_title(fold["expected"]["title"])


@allure.title(STORE["refusedCode"]["test"])
@allure.tag(STORE["refusedCode"]["tag"])
async def test_refused_code_says_why_and_takes_nothing_off():
    async with mobium_mcp() as mcp:
        refused = STORE["refusedCode"]
        cart = await _cart_with_a_mug(mcp)
        with allure.step("When the code EXPIRED20 is applied"):
            await cart.apply_code(refused["input"]["code"])
        with allure.step("Then the store says the code has expired"):
            await cart.expect_code_message(refused["expected"]["codeMessage"])
        with allure.step("And nothing is taken off"):
            await cart.expect_no_discount()


@allure.title(STORE["removeLastItem"]["test"])
@allure.tag(STORE["removeLastItem"]["tag"])
async def test_removing_the_last_item_asks_first():
    async with mobium_mcp() as mcp:
        cart = await _cart_with_a_mug(mcp)
        with allure.step("When the mug is taken off"):
            question = await cart.take_one_off(MUG)
        with allure.step("Then the store asks before removing it"):
            assert STORE["removeLastItem"]["expected"]["question"] in question
        with allure.step("When the question is canceled"):
            await cart.answer("Cancel")
        with allure.step("Then the cart still has one mug"):
            await cart.expect_quantity(MUG, 1)
        with allure.step("When the mug is taken off again and that is confirmed"):
            await cart.take_one_off(MUG)
            await cart.answer("Remove")
        with allure.step("Then the cart is empty"):
            await cart.expect_empty()


@allure.title(STORE["addressErrors"]["test"])
@allure.tag(STORE["addressErrors"]["tag"])
async def test_address_form_says_what_is_missing():
    async with mobium_mcp() as mcp:
        errors = STORE["addressErrors"]["expected"]
        cart = await _cart_with_a_mug(mcp)
        with allure.step("And standard delivery is chosen at checkout"):
            checkout = await cart.checkout()
            await checkout.choose_delivery(PURCHASE["input"]["delivery"])
        with allure.step("When the address is submitted with only the ZIP 123"):
            await checkout.submit_address_with_only_zip(STORE["addressErrors"]["input"]["zip"])
        with allure.step("Then the form says what is wrong with the name, the state and the ZIP"):
            await checkout.expect_field_error("name", errors["name"])
            await checkout.expect_field_error("state", errors["state"])
            await checkout.expect_field_error("zip", errors["zip"])


async def test_map_lists_the_products_with_refs():
    async with mobium_mcp() as mcp:
        lines = await (await CatalogScreen(mcp).launch_fresh()).map_lines()
        for product in ("Logo Tee", "Map Before You Tap Hoodie"):  # the first row
            assert any(f" {product} " in line for line in lines), f"{product} not in {lines}"
        assert all(line.startswith("@e") for line in lines if line.strip())


async def _cart_with_a_mug(mcp):
    with allure.step("Given the cart is open with one mug in it"):
        product = await (await CatalogScreen(mcp).launch_fresh()).open_product(MUG)
        await product.add_to_cart()
        return await product.view_cart()
