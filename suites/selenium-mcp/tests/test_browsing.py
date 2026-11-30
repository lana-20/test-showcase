"""Drive the demo app through Selenium MCP tool calls, as an agent would.
Page objects (pages/screens.py) own every locator and tool call. Each test
starts and quits its own server and browser."""

import allure

from pages.screens import DEMO_USER, BoardPage, CatalogPage, LoginPage
from sel_mcp import selenium_mcp

pytestmark = [allure.epic("Selenium MCP server"), allure.feature("Browsing")]


async def test_sign_in_flow(base_url):
    async with selenium_mcp() as mcp:
        await (await LoginPage(mcp, base_url).open()).sign_in(*DEMO_USER)
        board = await BoardPage(mcp, base_url).wait_loaded()
        assert (await board.url()).endswith("/board.html")


async def test_wrong_password_message(base_url):
    async with selenium_mcp() as mcp:
        login = await LoginPage(mcp, base_url).open()
        await login.sign_in("demo", "wrong")
        await login.wait_error("Wrong username or password.")
        assert (await login.url()).endswith("/index.html")


async def test_add_and_complete_task(base_url):
    async with selenium_mcp() as mcp:
        await (await LoginPage(mcp, base_url).open()).sign_in(*DEMO_USER)
        board = await BoardPage(mcp, base_url).wait_loaded()
        await board.add("Check MCP results")
        await board.wait_remaining("1 task left")
        assert await board.task_count() == 1
        await board.complete("Check MCP results")
        await board.wait_remaining("0 tasks left")


async def test_catalog_search_ignores_case(base_url):
    async with selenium_mcp() as mcp:
        await (await LoginPage(mcp, base_url).open("index.html?next=catalog.html")).sign_in(*DEMO_USER)
        catalog = await CatalogPage(mcp, base_url).wait_loaded()
        await catalog.search("pixel")
        await catalog.wait_status("2 devices")
