"""Page objects over MCP tool calls. They own every selector and every tool
call that drives the demo app, so the browsing tests read as user steps. The
protocol tests call tools directly, because the tools are what they test."""

from __future__ import annotations

import allure

from mcp_client import VibiumMCP

DEMO_USER = ("demo", "tide-pass")


class McpPage:
    def __init__(self, mcp: VibiumMCP, base_url: str):
        self.mcp = mcp
        self.base_url = base_url

    async def url(self) -> str:
        return (await self.mcp.ok("browser_get_url")).text

    async def stored(self, key: str) -> str:
        """A value the app keeps in localStorage, read in the page."""
        result = await self.mcp.ok("browser_evaluate", expression=f"localStorage.getItem({key!r})")
        return result.text.strip('"')


class LoginPage(McpPage):
    USERNAME = "#username"
    PASSWORD = "#password"
    SIGN_IN = "[data-testid=sign-in]"
    SIGN_IN_LABEL = '"Sign in"'  # how browser_map names the button

    async def open(self) -> "LoginPage":
        with allure.step("Open the sign-in page"):
            await self.mcp.ok("browser_navigate", url=self.base_url + "index.html")
        return self

    async def sign_in(self, username: str, password: str) -> None:
        with allure.step(f'Sign in as "{username}"'):
            await self.mcp.ok("browser_fill", selector=self.USERNAME, text=username)
            await self.mcp.ok("browser_fill", selector=self.PASSWORD, text=password)
            await self.mcp.ok("browser_click", selector=self.SIGN_IN)

    async def wait_error(self, message: str) -> None:
        with allure.step(f'Error reads "{message}"'):
            await self.mcp.ok("browser_wait_for_text", text=message, timeout=10000)

    async def sign_in_ref(self) -> str:
        """The @ref browser_map gives the Sign in button."""
        lines = (await self.mcp.ok("browser_map")).text.splitlines()
        return next(line.split()[0] for line in lines if self.SIGN_IN_LABEL in line)

    async def click_ref(self, ref: str) -> None:
        with allure.step(f"Click {ref}"):
            await self.mcp.ok("browser_click", selector=ref)


class BoardPage(McpPage):
    GREETING = "[data-testid=greeting]"
    NEW_TASK = "[data-testid=new-task]"
    TASK = "[data-testid=task]"
    TOGGLE = "[data-testid=toggle]"
    REMAINING = "[data-testid=remaining]"

    async def wait_loaded(self) -> "BoardPage":
        with allure.step("Wait for the task board"):
            await self.mcp.ok("browser_wait_for_url", pattern="/board.html", timeout=10000)
        return self

    async def greeting(self) -> str:
        return (await self.mcp.ok("browser_get_text", selector=self.GREETING)).text

    async def add(self, title: str) -> None:
        with allure.step(f'Add task "{title}"'):
            await self.mcp.ok("browser_fill", selector=self.NEW_TASK, text=title)
            await self.mcp.ok("browser_press", key="Enter", selector=self.NEW_TASK)

    async def task_count(self) -> int:
        return int((await self.mcp.ok("browser_count", selector=self.TASK)).text)

    async def complete_first(self) -> None:
        with allure.step("Complete the first task"):
            await self.mcp.ok("browser_set", selector=self.TOGGLE)

    async def first_is_done(self) -> bool:
        return (await self.mcp.ok("browser_is_set", selector=self.TOGGLE)).text.lower() == "true"

    async def remaining(self) -> str:
        return (await self.mcp.ok("browser_get_text", selector=self.REMAINING)).text
