"""The MCP contract itself: handshake, tool catalog and schemas, permissions
and error results. These tests call tools directly, because the tools are what
they test. Each one starts and quits its own server with `async with
mobium_mcp()`."""

import allure

from mobium_mcp import PACKAGE, mobium_mcp

pytestmark = [allure.epic("Mobium MCP server"), allure.feature("Protocol")]

CORE_TOOLS = {
    "app_session", "app_launch", "app_terminate", "app_map", "app_tap", "app_fill", "app_set",
    "app_wait_for", "app_text", "app_screenshot", "app_install",
}


async def test_handshake_identifies_mobium():
    async with mobium_mcp(open_session=False) as mcp:
        assert mcp.server_info.name == "mobium"
        assert mcp.server_info.version


async def test_tool_catalog_has_core_tools_with_object_schemas():
    async with mobium_mcp(open_session=False) as mcp:
        tools = await mcp.tools()
        missing = CORE_TOOLS - tools.keys()
        assert not missing, f"missing tools: {sorted(missing)}"
        for name in CORE_TOOLS:
            assert tools[name].input_schema.get("type") == "object", name
            assert tools[name].description, f"{name} has no description"
        # app_set is idempotent and takes the state to reach, so one tool both checks and unchecks.
        assert tools["app_set"].input_schema["properties"]["value"]["type"] == "boolean"
        conditions = tools["app_wait_for"].input_schema["properties"]["condition"]["enum"]
        assert {"visible", "hidden", "value", "checked", "unchecked"} <= set(conditions)


async def test_read_only_server_refuses_to_act():
    """--read-only lets an agent look but not act. Even starting a session is
    acting, so the refusal names the flag that set it."""
    async with mobium_mcp("--read-only", open_session=False) as mcp:
        for name, args in (("app_session", {"action": "start"}), ("app_tap", {"target": 'text="Login Demo"'})):
            refused = await mcp.call(name, **args)
            assert refused.is_error, f"{name} was allowed"
            assert "only reading" in refused.text and "--read-only" in refused.text, refused.text


async def test_missing_element_is_an_error_result_with_a_remedy():
    async with mobium_mcp() as mcp:
        await mcp.ok("app_launch", app=PACKAGE)
        missing = await mcp.call("app_tap", target="testid=noSuchButton")
        assert missing.is_error
        assert "noSuchButton" in missing.text
        assert "app_map" in missing.text  # it says what to do next
        # A tool error is a result, not a broken connection: keep going.
        await mcp.ok("app_map")


async def test_screenshot_returns_png():
    async with mobium_mcp() as mcp:
        shot = await mcp.ok("app_screenshot")
        assert shot.images, f"no image content block: {shot.text[:200]}"
        assert shot.images[0][:8] == b"\x89PNG\r\n\x1a\n"
