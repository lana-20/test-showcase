"""The page objects' Browser (suites/mcp-common/store_pages.py), through the
Vibium MCP server's tools. They take a CSS selector and wait for the element."""

from __future__ import annotations

from showcase_mcp import McpClient
from store_pages import Browser, Element


class VibiumBrowser(Browser):
    def __init__(self, mcp: McpClient):
        self.mcp = mcp

    async def open(self, url: str) -> None:
        await self.mcp.ok("browser_navigate", url=url)

    async def click(self, element: Element) -> None:
        await self.mcp.ok("browser_click", selector=element.css)

    async def fill(self, element: Element, text: str) -> None:
        await self.mcp.ok("browser_fill", selector=element.css, text=text)

    async def choose(self, element: Element, value: str) -> None:
        await self.mcp.ok("browser_select", selector=element.css, value=value)

    async def read(self, expression: str) -> str:
        return (await self.mcp.ok("browser_evaluate", expression=expression)).text
