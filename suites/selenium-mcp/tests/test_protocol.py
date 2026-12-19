"""The MCP contract itself: handshake, tool catalog and schemas, error
results. These tests call tools directly, because the tools are what they
test. Each one starts and quits its own server and browser with
`async with selenium_mcp()`."""

import allure

from sel_mcp import selenium_mcp

pytestmark = [allure.epic("Selenium MCP server"), allure.feature("Protocol")]

CORE_TOOLS = {
    "start_browser", "navigate", "interact", "send_keys", "get_element_text", "get_element_attribute",
    "execute_script", "take_screenshot", "press_key", "close_session",
}
STRATEGIES = {"id", "css", "xpath", "name", "tag", "class"}


async def test_handshake_identifies_selenium():
    async with selenium_mcp() as mcp:
        assert "selenium" in mcp.server_info.name.lower()
        assert mcp.server_info.version


async def test_tool_catalog_has_core_tools_with_object_schemas():
    async with selenium_mcp() as mcp:
        tools = await mcp.tools()
        missing = CORE_TOOLS - tools.keys()
        assert not missing, f"missing tools: {sorted(missing)}"
        for name in CORE_TOOLS:
            assert tools[name].input_schema.get("type") == "object", name
            assert tools[name].description, f"{name} has no description"
        # Elements are found by a WebDriver locator strategy and a value.
        by = tools["interact"].input_schema["properties"]["by"]
        assert set(by["enum"]) == STRATEGIES
        assert {"action", "by", "value"} <= set(tools["interact"].input_schema["required"])


async def test_missing_element_is_an_error_result_and_session_survives(base_url):
    async with selenium_mcp() as mcp:
        await mcp.ok("navigate", url=base_url + "shop/index.html")
        missing = await mcp.call("interact", action="click", by="id", value="does-not-exist", timeout=1000)
        assert missing.is_error
        assert "timed out" in missing.text.lower()
        # A tool error is a result, not a broken connection: keep going.
        title = await mcp.ok("execute_script", script="return document.title")
        assert title.text == "Morpho Market"


async def test_unknown_tool_is_an_error_result():
    async with selenium_mcp() as mcp:
        result = await mcp.call("teleport")
        assert result.is_error


async def test_screenshot_returns_png(base_url):
    async with selenium_mcp() as mcp:
        await mcp.ok("navigate", url=base_url + "shop/index.html")
        shot = await mcp.ok("take_screenshot")
        assert shot.images, "no image content block"
        assert shot.images[0][:8] == b"\x89PNG\r\n\x1a\n"
