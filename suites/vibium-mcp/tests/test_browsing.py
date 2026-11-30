"""Drive the demo app through MCP tool calls, as an agent would. Page objects
(pages/screens.py) own the selectors and the tool calls.

Each test starts its own `vibium mcp` server and browser with `async with
vibium_mcp()` and quits both when the block ends, so tests share nothing and
run in parallel. (An async-with in the test, not a pytest fixture: the MCP
SDK's stdio transport must be entered and left in the same task.)"""

import allure

from mcp_client import vibium_mcp
from pages.screens import DEMO_USER, BoardPage, LoginPage

pytestmark = [allure.epic("Vibium MCP server"), allure.feature("Browsing")]


async def test_sign_in_flow(base_url):
    async with vibium_mcp() as mcp:
        await (await LoginPage(mcp, base_url).open()).sign_in(*DEMO_USER)
        board = await BoardPage(mcp, base_url).wait_loaded()
        assert await board.greeting() == "Signed in as demo"


async def test_wrong_password_message(base_url):
    async with vibium_mcp() as mcp:
        login = await LoginPage(mcp, base_url).open()
        await login.sign_in("demo", "wrong")
        await login.wait_error("Wrong username or password.")
        assert (await login.url()).endswith("/index.html")


async def test_map_refs_can_be_acted_on(base_url):
    async with vibium_mcp() as mcp:
        login = await LoginPage(mcp, base_url).open()
        ref = await login.sign_in_ref()
        assert ref.startswith("@e")
        await login.click_ref(ref)
        await login.wait_error("Enter a username and a password.")


async def test_add_and_complete_task(base_url):
    async with vibium_mcp() as mcp:
        await (await LoginPage(mcp, base_url).open()).sign_in(*DEMO_USER)
        board = await BoardPage(mcp, base_url).wait_loaded()
        await board.add("Check MCP results")
        assert await board.task_count() == 1
        await board.complete_first()
        assert await board.first_is_done()
        assert await board.remaining() == "0 tasks left"


async def test_screenshot_returns_png(base_url):
    async with vibium_mcp() as mcp:
        await LoginPage(mcp, base_url).open()
        shot = await mcp.ok("browser_screenshot")
        assert shot.images, "no image content block"
        assert shot.images[0][:8] == b"\x89PNG\r\n\x1a\n"


async def test_evaluate_reads_app_state(base_url):
    async with vibium_mcp() as mcp:
        await (await LoginPage(mcp, base_url).open()).sign_in(*DEMO_USER)
        board = await BoardPage(mcp, base_url).wait_loaded()
        assert await board.stored("tp-user") == "demo"
