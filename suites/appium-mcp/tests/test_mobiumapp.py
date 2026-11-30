"""Drive MobiumApp through Appium MCP tool calls, as an agent would. Screen
objects (screens/mobiumapp.py) own every locator and tool call. Each test
starts and quits its own server and Appium session, which launches the app."""

import allure

from appium_mcp import appium_mcp
from screens.mobiumapp import PASSWORD, USER, DialogScreen, FeedScreen, FormScreen, HomeScreen, LoginScreen

pytestmark = [allure.epic("Appium MCP server"), allure.feature("MobiumApp")]


async def test_home_lists_the_demos():
    async with appium_mcp() as mcp:
        home = HomeScreen(mcp)
        for demo in HomeScreen.DEMOS:
            assert await home.has_demo(demo), demo


async def test_wrong_password_is_refused():
    async with appium_mcp() as mcp:
        await HomeScreen(mcp).open("login")
        login = LoginScreen(mcp)
        await login.sign_in(USER, "wrongpass")
        assert await login.error() == "Incorrect username or password."


async def test_sign_in_waits_for_the_welcome():
    async with appium_mcp() as mcp:
        await HomeScreen(mcp).open("login")
        login = LoginScreen(mcp)
        await login.sign_in(USER, PASSWORD)
        assert await login.welcome() == "Welcome, mobium!"


async def test_form_controls_report_their_state():
    async with appium_mcp() as mcp:
        await HomeScreen(mcp).open("form")
        form = FormScreen(mcp)
        await form.expect_state("notify=false terms=false plan=free theme=light")
        for control in ("termsCheck", "planPro", "darkSwitch"):
            await form.toggle(control)
        await form.expect_state("notify=false terms=true plan=pro theme=dark")
        await form.toggle("termsCheck")
        await form.expect_state("notify=false terms=false plan=pro theme=dark")


async def test_two_button_dialog_is_read_and_answered():
    async with appium_mcp() as mcp:
        await HomeScreen(mcp).open("dialogs")
        dialogs = DialogScreen(mcp)
        assert await dialogs.open_two_button_dialog() == "They will be lost."
        await dialogs.discard()
        await dialogs.expect_outcome("two-button: Discard")


async def test_scrolling_to_a_row_on_the_next_page():
    async with appium_mcp() as mcp:
        await HomeScreen(mcp).open("feed")
        feed = FeedScreen(mcp)
        await feed.tap_row(25)
        await feed.expect_tapped(25)
