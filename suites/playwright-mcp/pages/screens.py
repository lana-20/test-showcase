"""Page objects over Playwright MCP tool calls.

Playwright MCP addresses elements by ref (e14), taken from the accessibility
snapshot that browser_snapshot returns. A ref is valid only for the snapshot
it came from, so every action takes a fresh snapshot, finds the element by its
role and accessible name, and acts on that ref. The page objects own those
roles and names, and every tool call; the browsing tests read as user steps.
"""

from __future__ import annotations

import json
import re

import allure

from showcase_mcp import McpClient

DEMO_USER = ("demo", "tide-pass")

# A snapshot line: `- button "Sign in" [ref=e14] [cursor=pointer]`. After a
# navigation, refs carry a page prefix (f2e12), so a ref is tied to one page load.
_LINE = re.compile(r'^\s*- (?P<role>[\w-]+)(?: "(?P<name>(?:[^"\\]|\\.)*)")?.*?\[ref=(?P<ref>(?:f\d+)?e\d+)\]')


def find_ref(snapshot: str, role: str, name: str) -> str:
    """The ref of the one element with this role and exact accessible name."""
    hits = [m["ref"] for m in map(_LINE.match, snapshot.splitlines())
            if m and m["role"] == role and (m["name"] or "") == name]
    if len(hits) != 1:
        raise AssertionError(f'{len(hits)} elements are {role} "{name}" in the snapshot, not one')
    return hits[0]


class McpPage:
    def __init__(self, mcp: McpClient, base_url: str):
        self.mcp = mcp
        self.base_url = base_url

    async def snapshot(self) -> str:
        return (await self.mcp.ok("browser_snapshot")).text

    async def ref(self, role: str, name: str) -> str:
        snap = await self.snapshot()
        try:
            return find_ref(snap, role, name)
        except AssertionError:
            allure.attach(snap, name="snapshot", attachment_type=allure.attachment_type.TEXT)
            raise

    async def click(self, role: str, name: str) -> None:
        await self.mcp.ok("browser_click", target=await self.ref(role, name), element=f'{role} "{name}"')

    async def type(self, role: str, name: str, text: str, submit: bool = False) -> None:
        await self.mcp.ok("browser_type", target=await self.ref(role, name), element=f'{role} "{name}"',
                          text=text, submit=submit)

    async def wait_text(self, text: str) -> None:
        with allure.step(f'Wait for "{text}"'):
            await self.mcp.ok("browser_wait_for", text=text, time=10)

    async def read(self, expression: str):
        """A value computed in the page, for checks the snapshot does not show."""
        result = await self.mcp.ok("browser_evaluate", function=f"() => {expression}")
        return json.loads(result.text.split("### Result\n", 1)[1].split("\n###", 1)[0])

    async def url(self) -> str:
        return await self.read("location.href")


class LoginPage(McpPage):
    async def open(self, path: str = "index.html") -> "LoginPage":
        with allure.step(f"Open {path}"):
            await self.mcp.ok("browser_navigate", url=self.base_url + path)
        return self

    async def sign_in(self, username: str, password: str) -> None:
        with allure.step(f'Sign in as "{username}"'):
            await self.type("textbox", "Username", username)
            await self.type("textbox", "Password", password)
            await self.click("button", "Sign in")

    async def submit_empty(self) -> None:
        with allure.step("Sign in with empty fields"):
            await self.click("button", "Sign in")


class BoardPage(McpPage):
    async def wait_loaded(self) -> "BoardPage":
        await self.wait_text("Signed in as demo")
        return self

    async def add(self, title: str) -> None:
        with allure.step(f'Add task "{title}"'):
            await self.type("textbox", "New task", title, submit=True)
            await self.wait_text(title)

    async def complete(self, title: str) -> None:
        with allure.step(f'Complete "{title}"'):
            await self.click("checkbox", f"Complete {title}")

    async def task_count(self) -> int:
        return await self.read("document.querySelectorAll('[data-testid=task]').length")

    async def remaining(self) -> str:
        return await self.read("document.querySelector('[data-testid=remaining]').textContent")

    async def stored_user(self) -> str:
        return await self.read("JSON.parse(localStorage.getItem('tp-user'))")


class CatalogPage(McpPage):
    async def open(self) -> "CatalogPage":
        with allure.step("Open the catalog and wait for devices to load"):
            await self.mcp.ok("browser_navigate", url=self.base_url + "catalog.html")
            await self.wait_text("6 devices")
        return self

    async def search(self, text: str) -> None:
        with allure.step(f'Search for "{text}"'):
            await self.type("searchbox", "Search devices", text)

    async def result_names(self) -> list[str]:
        return await self.read(
            "[...document.querySelectorAll('[data-testid=result] span')].map(e => e.textContent)")
