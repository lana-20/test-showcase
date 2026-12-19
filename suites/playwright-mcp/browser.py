"""The page objects' Browser (suites/mcp-common/store_pages.py), through the
Playwright MCP server's tools.

Playwright MCP addresses an element by ref (e14), taken from the accessibility
snapshot that browser_snapshot returns. A ref is valid only for the snapshot it
came from, so every action takes fresh snapshots until one has the element, by
its role and accessible name, and acts on that ref."""

from __future__ import annotations

import asyncio
import json
import re
import time

import allure

from showcase_mcp import McpClient
from store_pages import POLL_S, WAIT_S, Browser, Element

# A snapshot line: `- button "Sign in" [ref=e14] [cursor=pointer]`. After a
# navigation, refs carry a page prefix (f2e12), so a ref is tied to one page load.
# YAML quotes the line when the name holds a colon: `- 'radio "Pickup: ..." [ref=e9]'`.
_LINE = re.compile(r"^\s*- '?(?P<role>[\w-]+)(?: \"(?P<name>(?:[^\"\\]|\\.)*)\")?.*?\[ref=(?P<ref>(?:f\d+)?e\d+)\]")


def find_ref(snapshot: str, element: Element) -> str:
    """The ref of the one element with this role and accessible name."""
    hits = [m["ref"] for m in map(_LINE.match, snapshot.splitlines())
            if m and m["role"] == element.role and element.named(m["name"] or "")]
    if len(hits) != 1:
        raise LookupError(f'{len(hits)} elements are {element.role} "{element.name}" in the snapshot, not one')
    return hits[0]


class PlaywrightBrowser(Browser):
    def __init__(self, mcp: McpClient):
        self.mcp = mcp

    async def open(self, url: str) -> None:
        await self.mcp.ok("browser_navigate", url=url)

    async def click(self, element: Element) -> None:
        await self._act("browser_click", element)

    async def fill(self, element: Element, text: str) -> None:
        await self._act("browser_type", element, text=text)

    async def choose(self, element: Element, value: str) -> None:
        await self._act("browser_select_option", element, values=[value])

    async def read(self, expression: str) -> str:
        result = await self.mcp.ok("browser_evaluate", function=f"() => {expression}")
        return json.loads(result.text.split("### Result\n", 1)[1].split("\n###", 1)[0])

    async def _act(self, tool: str, element: Element, **arguments) -> None:
        await self.mcp.ok(tool, target=await self._ref(element), element=f'{element.role} "{element.name}"', **arguments)

    async def _ref(self, element: Element) -> str:
        deadline = time.monotonic() + WAIT_S
        while True:
            snapshot = (await self.mcp.ok("browser_snapshot")).text
            try:
                return find_ref(snapshot, element)
            except LookupError:
                if time.monotonic() > deadline:
                    allure.attach(snapshot, name="snapshot", attachment_type=allure.attachment_type.TEXT)
                    raise
                await asyncio.sleep(POLL_S)
