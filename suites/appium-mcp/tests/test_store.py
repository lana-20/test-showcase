"""One store behavior per test, through Appium MCP tool calls, as an agent would
make them. Screen objects (screens/morphomarket.py) own every locator and tool
call. Each test starts and quits its own server and Appium session."""

import allure

from appium_mcp import appium_mcp
from screens.morphomarket import CatalogScreen

pytestmark = [allure.epic("Appium MCP server"), allure.feature("Morpho Market: store")]


async def cart_with_a_mug(mcp):
    product = await (await CatalogScreen(mcp).launch_fresh()).open_product("mug")
    await product.add_to_cart()
    return await product.view_cart()


async def test_a_product_below_the_fold_is_scrolled_to():
    async with appium_mcp() as mcp:
        product = await (await CatalogScreen(mcp).launch_fresh()).open_product("stickers")
        await product.expect_title("CHALLENGES Sticker Pack")


async def test_refused_code_says_why_and_takes_nothing_off():
    async with appium_mcp() as mcp:
        cart = await cart_with_a_mug(mcp)
        await cart.apply_code("EXPIRED20")
        await cart.expect_code_message("That code has expired.")
        await cart.expect_no_discount()


async def test_removing_the_last_item_asks_first():
    async with appium_mcp() as mcp:
        cart = await cart_with_a_mug(mcp)
        assert "Remove Wait For It Mug?" in await cart.take_one_off("mug")
        await cart.answer("Cancel")
        await cart.expect_quantity("mug", 1)
        await cart.take_one_off("mug")
        await cart.answer("Remove")
        await cart.expect_empty()


async def test_address_form_says_what_is_missing():
    async with appium_mcp() as mcp:
        checkout = await (await cart_with_a_mug(mcp)).checkout()
        await checkout.choose_delivery("standard")
        await checkout.submit_address_with_only_zip("123")
        await checkout.expect_field_error("name", "Enter your name.")
        await checkout.expect_field_error("state", "Choose a state.")
        await checkout.expect_field_error("zip", "Enter a 5-digit ZIP code.")


async def test_catalog_lists_the_products():
    async with appium_mcp() as mcp:
        catalog = await CatalogScreen(mcp).launch_fresh()
        for product in ("tee", "hoodie"):  # the first row
            assert await catalog.lists(product), product
