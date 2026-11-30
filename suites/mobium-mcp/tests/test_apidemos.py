"""Drive ApiDemos through Mobium MCP tool calls, as an agent would. Screen
objects (screens/apidemos.py) own every locator and tool call. Each test
starts and quits its own server and Mobium session, and launches ApiDemos
fresh."""

import allure

from mobium_mcp import mobium_mcp
from screens.apidemos import AlertDialogsScreen, ControlsScreen, HomeScreen

pytestmark = [allure.epic("Mobium MCP server"), allure.feature("ApiDemos")]


async def test_map_lists_the_home_categories_with_refs():
    async with mobium_mcp() as mcp:
        lines = await (await HomeScreen(mcp).launch_fresh()).map_lines()
        for category in HomeScreen.CATEGORIES:
            assert any(f" {category} " in line for line in lines), f"{category} not in {lines}"
        assert all(line.startswith("@e") for line in lines if line.strip())


async def test_tap_scrolls_to_views_and_fill_replaces_the_value():
    async with mobium_mcp() as mcp:
        await (await HomeScreen(mcp).launch_fresh()).open("Views", "Controls", "1. Light Theme")
        controls = await ControlsScreen(mcp).wait_shown()
        await controls.fill_edit("Mobium MCP was here")
        await controls.fill_edit("and replaced it")


async def test_set_and_unset_a_checkbox():
    async with mobium_mcp() as mcp:
        await (await HomeScreen(mcp).launch_fresh()).open("Views", "Controls", "1. Light Theme")
        controls = await ControlsScreen(mcp).wait_shown()
        await controls.set_check(True)
        await controls.set_check(False)


async def test_dialog_is_read_and_answered():
    async with mobium_mcp() as mcp:
        await (await HomeScreen(mcp).launch_fresh()).open("App", "Alert Dialogs")
        dialogs = AlertDialogsScreen(mcp)
        assert "Lorem ipsum" in await dialogs.open_two_button_dialog()
        await dialogs.press_ok()
