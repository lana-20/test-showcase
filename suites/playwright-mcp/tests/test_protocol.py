"""The MCP contract itself: handshake, tool catalog and schemas, error
results, and the Playwright code each call reports. These tests call tools
directly, because the tools are what they test. Each one starts and quits its
own server with `async with playwright_mcp(tmp_path)`."""

import re

import allure

from browser import find_ref
from pw_mcp import playwright_mcp
from store_pages import Element

pytestmark = [allure.epic("Playwright MCP server"), allure.feature("Protocol")]

DRINKWARE = Element("category_drinkware", "button", "Drinkware")

CORE_TOOLS = {
    "browser_navigate", "browser_snapshot", "browser_click", "browser_type", "browser_select_option",
    "browser_wait_for", "browser_evaluate", "browser_take_screenshot", "browser_press_key", "browser_close",
}


async def test_handshake_identifies_playwright(tmp_path):
    async with playwright_mcp(tmp_path) as mcp:
        assert mcp.server_info.name == "Playwright"
        assert mcp.server_info.version


async def test_tool_catalog_has_core_tools_with_object_schemas(tmp_path):
    async with playwright_mcp(tmp_path) as mcp:
        tools = await mcp.tools()
        missing = CORE_TOOLS - tools.keys()
        assert not missing, f"missing tools: {sorted(missing)}"
        for name in CORE_TOOLS:
            assert tools[name].input_schema.get("type") == "object", name
            assert tools[name].description, f"{name} has no description"
        assert "url" in tools["browser_navigate"].input_schema.get("required", [])
        # Elements are addressed by a ref from the snapshot, not by a selector of the agent's choosing.
        assert "target" in tools["browser_click"].input_schema.get("required", [])


async def test_snapshot_gives_refs_for_roles_and_names(tmp_path, base_url):
    async with playwright_mcp(tmp_path) as mcp:
        await mcp.ok("browser_navigate", url=base_url + "shop/index.html")
        snapshot = (await mcp.ok("browser_snapshot")).text
        for element in (Element("searchField", "searchbox", "Search"), Element("sortMenu", "combobox", "Sort"), DRINKWARE):
            assert re.fullmatch(r"(f\d+)?e\d+", find_ref(snapshot, element))


async def test_a_call_reports_the_playwright_code_it_ran(tmp_path, base_url):
    async with playwright_mcp(tmp_path) as mcp:
        await mcp.ok("browser_navigate", url=base_url + "shop/index.html")
        ref = find_ref((await mcp.ok("browser_snapshot")).text, DRINKWARE)
        clicked = await mcp.ok("browser_click", target=ref, element='button "Drinkware"')
        # The button has a data-testid, and Playwright MCP prefers it for the code it reports.
        assert "await page.getByTestId('category_drinkware').click();" in clicked.text


async def test_unknown_ref_is_an_error_result_and_session_survives(tmp_path, base_url):
    async with playwright_mcp(tmp_path) as mcp:
        await mcp.ok("browser_navigate", url=base_url + "shop/index.html")
        missing = await mcp.call("browser_click", target="e999", element="a button that is not there")
        assert missing.is_error
        assert "not found" in missing.text.lower()
        # A tool error is a result, not a broken connection: keep going.
        title = await mcp.ok("browser_evaluate", function="() => document.title")
        assert "Morpho Market" in title.text


async def test_unknown_tool_is_an_error_result(tmp_path):
    async with playwright_mcp(tmp_path) as mcp:
        result = await mcp.call("browser_teleport")
        assert result.is_error
        assert "not found" in result.text.lower()


async def test_screenshot_returns_png(tmp_path, base_url):
    async with playwright_mcp(tmp_path) as mcp:
        await mcp.ok("browser_navigate", url=base_url + "shop/index.html")
        shot = await mcp.ok("browser_take_screenshot")
        assert shot.images, "no image content block"
        assert shot.images[0][:8] == b"\x89PNG\r\n\x1a\n"


async def test_a_ref_from_an_earlier_page_is_refused(tmp_path, base_url):
    """Refs belong to one page load. After a navigation, an old ref must be an
    error, not a click on whatever now has the same number."""
    async with playwright_mcp(tmp_path) as mcp:
        await mcp.ok("browser_navigate", url=base_url + "shop/index.html")
        old = find_ref((await mcp.ok("browser_snapshot")).text, DRINKWARE)
        await mcp.ok("browser_navigate", url=base_url + "shop/index.html?again=1")
        new = find_ref((await mcp.ok("browser_snapshot")).text, DRINKWARE)
        assert new != old, f"the same ref {old} after a navigation"
        stale = await mcp.call("browser_click", target=old, element='button "Drinkware" (before the navigation)')
        assert stale.is_error, stale.text
