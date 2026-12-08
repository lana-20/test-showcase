"""Fixtures. Each test starts and quits its own `mobium mcp` server and Mobium
session with `async with mobium_mcp()` (mobium_mcp.py). MobiumApp is installed
once per run. The tests take turns, because one emulator runs one app in
front: they are independent, but not run at the same time."""

from __future__ import annotations

import pathlib
import sys

import pytest

# The MCP client shared with the other MCP server suites.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "mcp-common"))
# Waits for the emulator, and retries a session setup the device dropped (android_device.py).
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-common"))


@pytest.fixture(scope="session", autouse=True)
def mobiumapp_installed():
    from mobium_mcp import install_mobiumapp
    install_mobiumapp()
