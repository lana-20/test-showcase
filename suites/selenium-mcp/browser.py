"""The page objects' Browser (suites/mcp-common/store_pages.py), through the
Selenium MCP server's tools. They take a locator strategy and a value, and wait
for the element."""

from __future__ import annotations

from showcase_mcp import McpClient
from store_pages import Browser, Element

WAIT_MS = 10_000


class SeleniumBrowser(Browser):
    def __init__(self, mcp: McpClient):
        self.mcp = mcp

    async def open(self, url: str) -> None:
        await self.mcp.ok("navigate", url=url)

    async def click(self, element: Element) -> None:
        await self._click(element.css)

    async def fill(self, element: Element, text: str) -> None:
        await self.mcp.ok("send_keys", by="css", value=element.css, text=text, timeout=WAIT_MS)

    async def choose(self, element: Element, value: str) -> None:
        # The server has no tool for a select; WebDriver chooses an option that is clicked.
        await self._click(f'{element.css} option[value="{value}"]')

    async def read(self, expression: str) -> str:
        return (await self.mcp.ok("execute_script", script=f"return {expression}")).text

    async def _click(self, css: str) -> None:
        await self.mcp.ok("interact", action="click", by="css", value=css, timeout=WAIT_MS)
