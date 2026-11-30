"""Starts the Selenium MCP server (@angiejones/mcp-selenium, pinned in
package.json) for one test, through the shared MCP client (suites/mcp-common),
and starts its browser."""

from __future__ import annotations

import contextlib
import os
import pathlib
from typing import AsyncIterator

import allure

from showcase_mcp import McpClient, mcp_session

SERVER = pathlib.Path(__file__).resolve().parent / "node_modules" / ".bin" / "mcp-selenium"


@contextlib.asynccontextmanager
async def selenium_mcp(browser: str = "chrome") -> AsyncIterator[McpClient]:
    """One server and one browser session for one test; both quit when the block ends."""
    async with mcp_session(str(SERVER), [], screenshot_tool="take_screenshot",
                           stop_tool="close_session") as client:
        with allure.step(f"Start the test's {browser} session"):
            headless = os.environ.get("HEADED") != "1"
            # --no-sandbox: Chrome's own sandbox needs user namespaces, which CI runners may block.
            options = {"headless": headless, "arguments": ["--no-sandbox"]}
            await client.ok("start_browser", browser=browser, options=options)
        yield client
