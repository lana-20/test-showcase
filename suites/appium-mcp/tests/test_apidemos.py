"""Drive ApiDemos through Appium MCP tool calls, as an agent would. Screen
objects (screens/apidemos.py) own every locator and tool call. Each test
starts and quits its own server and Appium session."""

import allure

from appium_mcp import appium_mcp
from screens.apidemos import AlertDialogsScreen, ControlsScreen, HomeScreen

pytestmark = [allure.epic("Appium MCP server"), allure.feature("ApiDemos")]


async def test_home_lists_the_demo_categories():
    async with appium_mcp() as mcp:
        home = HomeScreen(mcp)
        for category in HomeScreen.CATEGORIES:
            assert await home.has_row(category), category


async def test_scrolling_to_views_and_typing_into_a_field():
    async with appium_mcp() as mcp:
        await HomeScreen(mcp).open("Views", "Controls", "1. Light Theme")
        controls = ControlsScreen(mcp)
        await controls.type_into_edit("Appium MCP was here")
        assert await controls.edit_text() == "Appium MCP was here"


async def test_dialog_is_read_and_answered():
    async with appium_mcp() as mcp:
        await HomeScreen(mcp).open("App", "Alert Dialogs")
        dialogs = AlertDialogsScreen(mcp)
        assert "Lorem ipsum" in await dialogs.open_two_button_dialog()
        await dialogs.press_ok()
        await dialogs.wait_dialog_closed()
