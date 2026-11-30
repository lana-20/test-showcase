"""Starts the Playwright MCP server (@playwright/mcp, pinned in package.json)
for one test, through the shared MCP client (suites/mcp-common)."""

from __future__ import annotations

import contextlib
import os
import pathlib
from typing import AsyncIterator

from showcase_mcp import McpClient, mcp_session

SERVER = pathlib.Path(__file__).resolve().parent / "node_modules" / ".bin" / "playwright-mcp"


@contextlib.asynccontextmanager
async def playwright_mcp(output_dir: pathlib.Path) -> AsyncIterator[McpClient]:
    """One server and one in-memory browser profile for one test. `output_dir`
    is the test's own folder: the server writes its snapshots, logs and
    screenshots there, never in a folder another test uses."""
    args = ["--isolated", "--browser", "chromium", "--output-dir", str(output_dir)]
    if os.environ.get("HEADED") != "1":
        args.append("--headless")
    async with mcp_session(str(SERVER), args, screenshot_tool="browser_take_screenshot",
                           stop_tool="browser_close") as client:
        yield client
