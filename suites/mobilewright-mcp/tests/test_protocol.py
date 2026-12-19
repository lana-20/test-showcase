"""The MCP contract itself: handshake, tool catalog and schemas, and error
results. These tests call tools directly, because the tools are what they test.
Each one starts and quits its own server with `async with mobilewright_mcp()`."""

import allure

from mobilewright_mcp import PACKAGE, SERIAL, device_name, mobilewright_mcp

pytestmark = [allure.epic("Mobilewright MCP server"), allure.feature("Protocol")]

CORE_TOOLS = {
    "mobile_list_available_devices", "mobile_launch_app", "mobile_terminate_app", "mobile_clear_app_data",
    "mobile_list_elements_on_screen", "mobile_click_on_screen_at_coordinates", "mobile_fill_text",
    "mobile_press_button", "mobile_swipe_on_screen", "mobile_take_screenshot",
}


async def test_handshake_identifies_the_server():
    async with mobilewright_mcp(open_session=False) as mcp:
        assert mcp.server_info.name == "mobile-mcp"  # the server it wraps
        assert mcp.server_info.version


async def test_tool_catalog_has_core_tools_with_object_schemas():
    async with mobilewright_mcp(open_session=False) as mcp:
        tools = await mcp.tools()
        missing = CORE_TOOLS - tools.keys()
        assert not missing, f"missing tools: {sorted(missing)}"
        for name in CORE_TOOLS:
            assert tools[name].input_schema.get("type") == "object", name
            assert tools[name].description, f"{name} has no description"
        # Every call names its device, and a tap takes a ref or coordinates.
        assert "device" in tools["mobile_launch_app"].input_schema["properties"]
        assert {"ref", "x", "y"} <= tools["mobile_click_on_screen_at_coordinates"].input_schema["properties"].keys()


async def test_unknown_device_is_refused_and_the_server_keeps_working():
    async with mobilewright_mcp() as mcp:
        refused = await mcp.call("mobile_launch_app", device="no-such-device", packageName=PACKAGE)
        assert "no-such-device" in refused.text, f"{SERIAL}: {refused.text}"
        # A refused call is a result, not a broken connection: keep going.
        assert device_name() in (await mcp.ok("mobile_list_available_devices")).text


async def test_screenshot_returns_an_image():
    async with mobilewright_mcp() as mcp:
        shot = await mcp.ok("mobile_take_screenshot", device=device_name())
        assert shot.images, f"no image content block: {shot.text[:200]}"
        assert shot.images[0][:8] == b"\x89PNG\r\n\x1a\n" or shot.images[0][:3] == b"\xff\xd8\xff"
