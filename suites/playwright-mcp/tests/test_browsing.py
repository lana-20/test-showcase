"""Drive the demo app through Playwright MCP tool calls, as an agent would.
Page objects (pages/screens.py) find each element by role and name in a fresh
snapshot and own every tool call. Each test starts and quits its own server."""

import allure

from pages.screens import DEMO_USER, BoardPage, CatalogPage, LoginPage
from pw_mcp import playwright_mcp

pytestmark = [allure.epic("Playwright MCP server"), allure.feature("Browsing")]


async def test_sign_in_flow(tmp_path, base_url):
    async with playwright_mcp(tmp_path) as mcp:
        await (await LoginPage(mcp, base_url).open()).sign_in(*DEMO_USER)
        board = await BoardPage(mcp, base_url).wait_loaded()
        assert (await board.url()).endswith("/board.html")


async def test_wrong_password_message(tmp_path, base_url):
    async with playwright_mcp(tmp_path) as mcp:
        login = await LoginPage(mcp, base_url).open()
        await login.sign_in("demo", "wrong")
        await login.wait_text("Wrong username or password.")
        assert (await login.url()).endswith("/index.html")


async def test_empty_fields_are_rejected(tmp_path, base_url):
    async with playwright_mcp(tmp_path) as mcp:
        login = await LoginPage(mcp, base_url).open()
        await login.submit_empty()
        await login.wait_text("Enter a username and a password.")


async def test_add_and_complete_task(tmp_path, base_url):
    async with playwright_mcp(tmp_path) as mcp:
        await (await LoginPage(mcp, base_url).open()).sign_in(*DEMO_USER)
        board = await BoardPage(mcp, base_url).wait_loaded()
        await board.add("Check MCP results")
        assert await board.task_count() == 1
        await board.complete("Check MCP results")
        await board.wait_text("0 tasks left")
        assert await board.stored_user() == "demo"


async def test_catalog_search_ignores_case(tmp_path, base_url):
    async with playwright_mcp(tmp_path) as mcp:
        await (await LoginPage(mcp, base_url).open("index.html?next=catalog.html")).sign_in(*DEMO_USER)
        catalog = CatalogPage(mcp, base_url)
        await catalog.wait_text("6 devices")
        await catalog.search("pixel")
        await catalog.wait_text("2 devices")
        assert await catalog.result_names() == ["Pixel 8 · Android 15", "Pixel 7 emulator · Android 14"]
