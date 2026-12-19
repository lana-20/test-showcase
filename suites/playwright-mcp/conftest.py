"""Fixtures. Each test starts and quits its own Playwright MCP server and browser
with `async with playwright_mcp(tmp_path)` (pw_mcp.py), so tests share nothing and run in
parallel (pytest-xdist)."""

from __future__ import annotations

import contextlib
import pathlib
import sys

import pytest

# The MCP client, the store's pages and tests, and the demo app's server.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "mcp-common"))
pytest.register_assert_rewrite("store_pages", "store_tests")

from demo_app import base_url  # noqa: E402,F401


@pytest.fixture
def store(tmp_path):
    """Opens this suite's server and browser for one test: `async with store() as browser`."""
    from browser import PlaywrightBrowser
    from pw_mcp import playwright_mcp

    @contextlib.asynccontextmanager
    async def opened():
        async with playwright_mcp(tmp_path) as mcp:
            yield PlaywrightBrowser(mcp)

    return opened
