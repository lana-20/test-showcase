"""Fixtures. Each test starts and quits its own Mobilewright MCP server
with `async with mobilewright_mcp()` (mobilewright_mcp.py). Morpho Market is installed
once per run. The tests take turns, because one emulator runs one app in
front: they are independent, but not run at the same time."""

from __future__ import annotations

import contextlib
import pathlib
import sys

import pytest

# The MCP client shared with the other MCP server suites.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "mcp-common"))
# Waits for the emulator, and retries a session setup the device dropped (android_device.py).
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-common"))


@pytest.fixture(scope="session", autouse=True)
def store_installed():
    from mobilewright_mcp import install_store
    install_store()


@pytest.fixture
def store():
    """Opens this suite's server and session for one test: `async with store() as catalog`."""
    from mobilewright_mcp import mobilewright_mcp
    from screens.morphomarket import CatalogScreen

    @contextlib.asynccontextmanager
    async def opened():
        async with mobilewright_mcp() as mcp:
            yield CatalogScreen(mcp)

    return opened
