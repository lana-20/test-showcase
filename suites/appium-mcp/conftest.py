"""Fixtures. Each test starts and quits its own Appium MCP server and Appium
session with `async with appium_mcp()` (appium_mcp.py). The tests take turns,
because one emulator runs one app in front: they are independent, but not run
at the same time."""

from __future__ import annotations

import contextlib
import pathlib
import sys

import pytest

# The MCP client shared with the other MCP server suites.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "mcp-common"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-common"))


@pytest.fixture
def store():
    """Opens this suite's server and session for one test: `async with store() as catalog`."""
    from appium_mcp import appium_mcp
    from screens.morphomarket import CatalogScreen

    @contextlib.asynccontextmanager
    async def opened():
        async with appium_mcp() as mcp:
            yield CatalogScreen(mcp)

    return opened
