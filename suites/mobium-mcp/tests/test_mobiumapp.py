"""Drive MobiumApp through Mobium MCP tool calls, as an agent would. Screen
objects (screens/mobiumapp.py) own every locator and tool call. Each test
starts and quits its own server and Mobium session, and launches MobiumApp
fresh."""

import allure

from mobium_mcp import mobium_mcp
from screens.mobiumapp import PASSWORD, USER, DialogScreen, FeedScreen, FormScreen, HomeScreen, LoginScreen

pytestmark = [allure.epic("Mobium MCP server"), allure.feature("MobiumApp")]


async def open_screen(mcp, key, screen):
    await (await HomeScreen(mcp).launch_fresh()).open(key)
    return await screen(mcp).wait_shown()


async def test_map_lists_the_demos_with_refs():
    async with mobium_mcp() as mcp:
        lines = await (await HomeScreen(mcp).launch_fresh()).map_lines()
        for demo in HomeScreen.DEMOS:
            assert any(f" {demo} " in line for line in lines), f"{demo} not in {lines}"
        assert all(line.startswith("@e") for line in lines if line.strip())


async def test_wrong_password_is_refused():
    async with mobium_mcp() as mcp:
        login = await open_screen(mcp, "login", LoginScreen)
        await login.sign_in(USER, "wrongpass")
        assert await login.error() == "Incorrect username or password."


async def test_sign_in_waits_for_the_welcome():
    async with mobium_mcp() as mcp:
        login = await open_screen(mcp, "login", LoginScreen)
        await login.sign_in(USER, PASSWORD)
        assert await login.welcome() == "Welcome, mobium!"


async def test_form_controls_report_their_state():
    async with mobium_mcp() as mcp:
        form = await open_screen(mcp, "form", FormScreen)
        await form.expect_state("notify=false terms=false plan=free theme=light")
        await form.set_check("termsCheck", True)
        await form.choose_plan("pro")
        await form.set_check("darkSwitch", True)
        await form.expect_state("notify=false terms=true plan=pro theme=dark")
        await form.set_check("termsCheck", False)
        await form.expect_state("notify=false terms=false plan=pro theme=dark")


async def test_two_button_dialog_is_read_and_answered():
    async with mobium_mcp() as mcp:
        dialogs = await open_screen(mcp, "dialogs", DialogScreen)
        alert = await dialogs.open_two_button_dialog()
        assert "Discard changes?" in alert and "DISCARD" in alert
        await dialogs.press("Discard")
        await dialogs.expect_outcome("two-button: Discard")


async def test_tap_scrolls_to_a_row_on_the_next_page():
    async with mobium_mcp() as mcp:
        feed = await open_screen(mcp, "feed", FeedScreen)
        await feed.tap_row(25)
        await feed.expect_tapped(25)
