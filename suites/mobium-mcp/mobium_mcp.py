"""Starts `mobium mcp` (the pinned Mobium release) for one test, through the
shared MCP client (suites/mcp-common), and opens a Mobium session on the
Android emulator. Only the emulator is targeted (ANDROID_SERIAL, default
emulator-5554)."""

from __future__ import annotations

import asyncio
import contextlib
import os
import pathlib
from typing import AsyncIterator

import allure

import android_device
from showcase_mcp import McpClient, mcp_session

MOBIUM = os.environ.get("MOBIUM_BIN", "mobium")
SERIAL = os.environ.get("ANDROID_SERIAL", "emulator-5554")
APK = pathlib.Path(os.environ.get("APP_PATH", "apps/MobiumApp-android.apk")).resolve()
PACKAGE = "dev.mobium.mobiumapp"


@contextlib.asynccontextmanager
async def mobium_mcp(*flags: str, open_session: bool = True) -> AsyncIterator[McpClient]:
    """One server and one Mobium session for one test; both end with the block.
    `flags` go to `mobium mcp`, for example --read-only."""
    async with mcp_session(MOBIUM, ["mcp", "--device", SERIAL, *flags], screenshot_tool="app_screenshot") as client:
        if open_session:
            with allure.step(f"Start the test's Mobium session on {SERIAL}"):
                android_device.wait_until_ready()
                # Once more only if the device dropped while the session started.
                await android_device.asetup("the Mobium session start", lambda: client.ok("app_session", action="start"))
                # A CI emulator sometimes raises "<app> isn't responding" (Close app / Wait) over
                # the app; the Pixel Launcher did over MobiumApp. This rule presses Wait wherever
                # an action or a wait meets that dialog, and carries on. No test is retried.
                # "responding" alone, because newer Android writes "isn’t" with a typographic
                # apostrophe. The .NET suite declares the same rule (DeviceSession.cs).
                await client.ok("app_dialogs", clear=True)
                await client.ok("app_dialogs", when="responding", press="Wait")
        try:
            yield client
        finally:
            if open_session:
                with allure.step("Quit the test's Mobium session"):
                    await client.call("app_session", action="end")


def install_mobiumapp() -> None:
    """Install MobiumApp once per run, from a short MCP session of its own."""
    assert APK.exists(), f"MobiumApp APK not found at {APK}; set APP_PATH"

    async def install():
        async with mobium_mcp() as mcp:
            await mcp.ok("app_install", path=str(APK))

    asyncio.run(install())
