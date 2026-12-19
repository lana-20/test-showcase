"""Starts the Mobilewright MCP server (@mobilewright/mcp, pinned in
package.json; it wraps Mobile Next's mobile-mcp) for one test, through the
shared MCP client (suites/mcp-common). Only the emulator is targeted
(ANDROID_SERIAL, default emulator-5554)."""

from __future__ import annotations

import asyncio
import contextlib
import functools
import os
import pathlib
import subprocess
from typing import AsyncIterator

import allure

import android_device
from showcase_mcp import McpClient, mcp_session

SERVER = pathlib.Path(__file__).resolve().parent / "node_modules" / "@mobilewright" / "mcp" / "index.js"
SERIAL = os.environ.get("ANDROID_SERIAL", "emulator-5554")
APK = pathlib.Path(os.environ.get("APP_PATH", "apps/MorphoMarket-android.apk")).resolve()
PACKAGE = "dev.mobium.shop"


@functools.cache
def device_name() -> str:
    """The server names an emulator by its AVD, not by its adb serial."""
    named = os.environ.get("DEVICE_NAME")
    return named or subprocess.run(["adb", "-s", SERIAL, "emu", "avd", "name"], check=True, capture_output=True,
                                   text=True, timeout=30).stdout.splitlines()[0].strip()


@contextlib.asynccontextmanager
async def mobilewright_mcp(open_session: bool = True) -> AsyncIterator[McpClient]:
    """One server for one test; it ends with the block. The server has no session
    to open: every call names the device. So a test's session is the server and
    the app, which is terminated at the end."""
    async with mcp_session("node", [str(SERVER)], screenshot_tool="mobile_take_screenshot",
                           screenshot_args={"device": device_name()}) as client:
        if open_session:
            with allure.step(f"Start the test's Mobilewright session on {SERIAL}"):
                android_device.wait_until_ready()

                async def see_the_device():
                    listed = await client.ok("mobile_list_available_devices")
                    assert device_name() in listed.text, listed.text
                # Once more only if the device dropped (android_device.py).
                await android_device.asetup("the session start", see_the_device)
        try:
            yield client
        finally:
            if open_session:
                with allure.step("Quit the test's Mobilewright session"):
                    await client.call("mobile_terminate_app", device=device_name(), packageName=PACKAGE)


def install_store() -> None:
    """Install Morpho Market once per run, through a server of its own."""
    assert APK.exists(), f"Morpho Market APK not found at {APK}; set APP_PATH"

    async def install():
        async with mobilewright_mcp() as mcp:
            await mcp.ok("mobile_install_app", device=device_name(), path=str(APK))

    asyncio.run(install())
