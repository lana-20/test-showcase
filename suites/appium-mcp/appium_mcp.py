"""Starts the Appium MCP server (appium-mcp, pinned in package.json) for one
test, through the shared MCP client (suites/mcp-common), and opens an Appium
session on the Android emulator with MobiumApp. The UiAutomator2 driver runs
inside the server: no separate Appium server.

Only the emulator is ever selected (ANDROID_SERIAL, default emulator-5554),
and the iOS preparation tools are never called."""

from __future__ import annotations

import contextlib
import json
import os
import pathlib
import shutil
import subprocess
from typing import AsyncIterator

import allure

from showcase_mcp import McpClient, mcp_session

HERE = pathlib.Path(__file__).resolve().parent
SERVER = HERE / "node_modules" / "appium-mcp" / "dist" / "index.js"
APK = pathlib.Path(os.environ.get("APP_PATH", "apps/MobiumApp-android.apk")).resolve()
SERIAL = os.environ.get("ANDROID_SERIAL", "emulator-5554")
PACKAGE = "dev.mobium.mobiumapp"


def capabilities() -> str:
    return json.dumps({
        "appium:app": str(APK),
        "appium:appPackage": PACKAGE,
        "appium:appActivity": ".MainActivity",
        "appium:udid": SERIAL,
        "appium:disableWindowAnimation": True,
        "appium:autoGrantPermissions": True,
    })


def wait_for_device(timeout_s: int = 120) -> None:
    """A precondition, not a retry: the emulator is online and booted before a
    session is created. A device that drops mid-test still fails the test."""
    adb = shutil.which("adb") or "adb"
    with allure.step(f"Wait for {SERIAL} to be online and booted"):
        subprocess.run([adb, "-s", SERIAL, "wait-for-device"], check=True, timeout=timeout_s)
        boot = subprocess.run([adb, "-s", SERIAL, "shell", "getprop", "sys.boot_completed"],
                              capture_output=True, text=True, timeout=30)
        assert boot.stdout.strip() == "1", f"{SERIAL} is online but not booted: {boot.stdout!r}"


async def answer_not_responding(client: McpClient) -> None:
    """A CI emulator sometimes raises "<app> isn't responding" (Close app /
    Wait) over the app. Appium has no dialog rules, so if it is up, press
    Wait. Each session calls this as it starts, and the screen objects call it
    before a scroll and whenever a find misses. No test is retried."""
    with allure.step("Answer an \"isn't responding\" dialog if one is up"):
        found = await client.call("appium_find_element", strategy="id", selector="android:id/aerr_wait")
        if not found.is_error:
            element = found.text.split("elementId '", 1)[1].split("'", 1)[0]
            await client.ok("appium_gesture", action="tap", elementUUID=element)


async def capture_failure(client: McpClient) -> None:
    """Attach the screen and its page source while the Appium session is open.
    mcp_session's own screenshot comes after this block quits the session, too
    late to see anything."""
    with contextlib.suppress(Exception), allure.step("Capture the screen on failure"):
        await client.call("appium_screenshot", returnRawBase64=True)
        await client.call("appium_get_page_source")


@contextlib.asynccontextmanager
async def appium_mcp(open_session: bool = True) -> AsyncIterator[McpClient]:
    """One server and one Appium session for one test; both end with the block."""
    assert APK.exists(), f"MobiumApp APK not found at {APK}; set APP_PATH"
    # appium-mcp needs Node 24.22 or later; NODE_BIN can point at one.
    node = os.environ.get("NODE_BIN", "node")
    os.environ.setdefault("APPIUM_MCP_ON_CLIENT_DISCONNECT", "delete_all")
    # appium_screenshot saves a file unless asked for the image itself.
    async with mcp_session(node, [str(SERVER)], screenshot_tool="appium_screenshot",
                           screenshot_args={"returnRawBase64": True}) as client:
        if open_session:
            with allure.step(f"Start the test's Appium session on {SERIAL}"):
                wait_for_device()
                await client.ok("select_device", platform="android", deviceUdid=SERIAL)
                await client.ok("appium_session_management", action="create", platform="android",
                                capabilities=capabilities())
            await answer_not_responding(client)
        try:
            yield client
        except BaseException:
            if open_session:
                await capture_failure(client)
            raise
        finally:
            if open_session:
                with allure.step("Quit the test's Appium session"):
                    await client.call("appium_session_management", action="delete")
