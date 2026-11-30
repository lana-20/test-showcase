"""Starts `vibium mcp` for one test, through the shared MCP client
(suites/mcp-common/showcase_mcp.py)."""

from __future__ import annotations

import contextlib
import os
from typing import AsyncIterator

from showcase_mcp import McpClient, ToolResult, mcp_session
from vibium.binary import find_vibium_bin

VibiumMCP = McpClient  # the page objects' type name
__all__ = ["VibiumMCP", "ToolResult", "vibium_mcp"]


@contextlib.asynccontextmanager
async def vibium_mcp() -> AsyncIterator[McpClient]:
    args = ["mcp", "--screenshot-dir", ""]
    if os.environ.get("HEADED") != "1":
        args.append("--headless")
    async with mcp_session(find_vibium_bin(), args, screenshot_tool="browser_screenshot",
                           stop_tool="browser_stop") as client:
        yield client
