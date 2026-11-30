"""Starts the Appium MCP server (appium-mcp, pinned in package.json) for one
test, through the shared MCP client (suites/mcp-common), and opens an Appium
session on the Android emulator with ApiDemos. The UiAutomator2 driver runs
inside the server: no separate Appium server.

Only the emulator is ever selected (ANDROID_SERIAL, default emulator-5554),
and the iOS preparation tools are never called."""

from __future__ import annotations

import contextlib
import json
import os
import pathlib
from typing import AsyncIterator

import allure

from showcase_mcp import McpClient, mcp_session

HERE = pathlib.Path(__file__).resolve().parent
SERVER = HERE / "node_modules" / "appium-mcp" / "dist" / "index.js"
APK = pathlib.Path(os.environ.get("APP_PATH", "apps/ApiDemos-debug.apk")).resolve()
SERIAL = os.environ.get("ANDROID_SERIAL", "emulator-5554")
PACKAGE = "io.appium.android.apis"


def capabilities() -> str:
    return json.dumps({
        "appium:app": str(APK),
        "appium:appPackage": PACKAGE,
        "appium:appActivity": ".ApiDemos",
        "appium:udid": SERIAL,
        "appium:disableWindowAnimation": True,
        "appium:autoGrantPermissions": True,
    })


@contextlib.asynccontextmanager
async def appium_mcp(open_session: bool = True) -> AsyncIterator[McpClient]:
    """One server and one Appium session for one test; both end with the block."""
    assert APK.exists(), f"ApiDemos APK not found at {APK}; set APP_PATH"
    # appium-mcp needs Node 24.22 or later; NODE_BIN can point at one.
    node = os.environ.get("NODE_BIN", "node")
    os.environ.setdefault("APPIUM_MCP_ON_CLIENT_DISCONNECT", "delete_all")
    async with mcp_session(node, [str(SERVER)], screenshot_tool="appium_screenshot") as client:
        if open_session:
            with allure.step(f"Start the test's Appium session on {SERIAL}"):
                await client.ok("select_device", platform="android", deviceUdid=SERIAL)
                await client.ok("appium_session_management", action="create", platform="android",
                                capabilities=capabilities())
        try:
            yield client
        finally:
            if open_session:
                with allure.step("Quit the test's Appium session"):
                    await client.call("appium_session_management", action="delete")
