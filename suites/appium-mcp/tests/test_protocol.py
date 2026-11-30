"""The MCP contract itself: handshake, tool catalog and schemas, sessions and
error results. These tests call tools directly, because the tools are what
they test. Each one starts and quits its own server (and, where it needs one,
its own Appium session) with `async with appium_mcp()`."""

import allure
import pytest
from mcp.shared.exceptions import MCPError

from appium_mcp import appium_mcp

pytestmark = [allure.epic("Appium MCP server"), allure.feature("Protocol")]

CORE_TOOLS = {
    "select_device", "appium_session_management", "appium_find_element", "appium_gesture",
    "appium_set_value", "appium_get_text", "appium_app_lifecycle", "appium_screenshot", "appium_get_page_source",
}


async def test_handshake_identifies_appium():
    async with appium_mcp(open_session=False) as mcp:
        assert "appium" in mcp.server_info.name.lower()
        assert mcp.server_info.version


async def test_tool_catalog_has_core_tools_with_object_schemas():
    async with appium_mcp(open_session=False) as mcp:
        tools = await mcp.tools()
        missing = CORE_TOOLS - tools.keys()
        assert not missing, f"missing tools: {sorted(missing)}"
        for name in CORE_TOOLS:
            assert tools[name].input_schema.get("type") == "object", name
            assert tools[name].description, f"{name} has no description"
        strategies = tools["appium_find_element"].input_schema["properties"]["strategy"]["enum"]
        assert {"accessibility id", "id", "-android uiautomator", "xpath"} <= set(strategies)
        # Capabilities travel as a JSON string, not an object.
        caps = tools["appium_session_management"].input_schema["properties"]["capabilities"]
        assert caps.get("type") == "string"


async def test_one_session_is_open_for_the_test():
    async with appium_mcp() as mcp:
        listed = await mcp.ok("appium_session_management", action="list")
        assert listed.text.count("sessionId=") == 1, listed.text
        assert "UiAutomator2" in listed.text


async def test_missing_element_is_an_error_result_and_session_survives():
    async with appium_mcp() as mcp:
        missing = await mcp.call("appium_find_element", strategy="id", selector="io.appium.android.apis:id/nope")
        assert missing.is_error
        assert "could not be located" in missing.text
        # A tool error is a result, not a broken connection: keep going.
        found = await mcp.ok("appium_find_element", strategy="accessibility id", selector="Animation")
        assert "elementId" in found.text


async def test_unknown_tool_is_a_protocol_error():
    """An unknown tool is refused at the JSON-RPC level (-32602), as the MCP
    spec suggests, not returned as a tool result."""
    async with appium_mcp(open_session=False) as mcp:
        with pytest.raises(MCPError) as err:
            await mcp.call("appium_teleport")
        assert err.value.code == -32602
        assert "appium_teleport" in err.value.message


async def test_screenshot_returns_png():
    async with appium_mcp() as mcp:
        shot = await mcp.ok("appium_screenshot", returnRawBase64=True)
        assert shot.images, f"no image content block: {shot.text[:200]}"
        assert shot.images[0][:8] == b"\x89PNG\r\n\x1a\n"
