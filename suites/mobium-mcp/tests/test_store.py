"""One store behavior per test, through Mobium MCP tool calls, as an agent would
make them. Screen objects (screens/morphomarket.py) own every locator and tool
call. Each test starts and quits its own server and Mobium session."""

import allure

from mobium_mcp import mobium_mcp
from screens.morphomarket import CatalogScreen

pytestmark = [allure.epic("Mobium MCP server"), allure.feature("Morpho Market: store")]


async def cart_with_a_mug(mcp):
    product = await (await CatalogScreen(mcp).launch_fresh()).open_product("mug")
    await product.add_to_cart()
    return await product.view_cart()


async def test_a_product_below_the_fold_is_scrolled_to():
    async with mobium_mcp() as mcp:
        product = await (await CatalogScreen(mcp).launch_fresh()).open_product("stickers")
        await product.expect_title("CHALLENGES Sticker Pack")


async def test_refused_code_says_why_and_takes_nothing_off():
    async with mobium_mcp() as mcp:
        cart = await cart_with_a_mug(mcp)
        await cart.apply_code("EXPIRED20")
        await cart.expect_code_message("That code has expired.")
        await cart.expect_no_discount()


async def test_removing_the_last_item_asks_first():
    async with mobium_mcp() as mcp:
        cart = await cart_with_a_mug(mcp)
        assert "Remove Wait For It Mug?" in await cart.take_one_off("mug")
        await cart.answer("Cancel")
        await cart.expect_quantity("mug", 1)
        await cart.take_one_off("mug")
        await cart.answer("Remove")
        await cart.expect_empty()


async def test_address_form_says_what_is_missing():
    async with mobium_mcp() as mcp:
        checkout = await (await cart_with_a_mug(mcp)).checkout()
        await checkout.choose_delivery("standard")
        await checkout.submit_address_with_only_zip("123")
        await checkout.expect_field_error("name", "Enter your name.")
        await checkout.expect_field_error("state", "Choose a state.")
        await checkout.expect_field_error("zip", "Enter a 5-digit ZIP code.")


async def test_map_lists_the_products_with_refs():
    async with mobium_mcp() as mcp:
        lines = await (await CatalogScreen(mcp).launch_fresh()).map_lines()
        for product in ("Logo Tee", "Map Before You Tap Hoodie"):  # the first row
            assert any(f" {product} " in line for line in lines), f"{product} not in {lines}"
        assert all(line.startswith("@e") for line in lines if line.strip())
