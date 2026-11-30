"""Page objects over Selenium MCP tool calls. Selenium MCP finds elements by a
locator strategy (id, css, xpath, name, tag, class) and value, and waits for
each element itself. The page objects own every locator and tool call, so the
browsing tests read as user steps."""

from __future__ import annotations

import allure

from showcase_mcp import McpClient

DEMO_USER = ("demo", "tide-pass")
WAIT_MS = 10_000


class McpPage:
    def __init__(self, mcp: McpClient, base_url: str):
        self.mcp = mcp
        self.base_url = base_url

    async def go(self, path: str) -> None:
        await self.mcp.ok("navigate", url=self.base_url + path)

    async def type(self, by: str, value: str, text: str) -> None:
        await self.mcp.ok("send_keys", by=by, value=value, text=text, timeout=WAIT_MS)

    async def click(self, by: str, value: str) -> None:
        await self.mcp.ok("interact", action="click", by=by, value=value, timeout=WAIT_MS)

    async def text_of(self, css: str) -> str:
        return (await self.mcp.ok("get_element_text", by="css", value=css, timeout=WAIT_MS)).text

    async def script(self, js: str) -> str:
        return (await self.mcp.ok("execute_script", script=js)).text

    async def url(self) -> str:
        return await self.script("return location.href")

    async def wait_text(self, css: str, expected: str) -> None:
        """Wait in the browser, not with a sleep. The script returns a promise
        that WebDriver awaits; it polls once a frame until the text shows."""
        with allure.step(f'Wait for {css} to read "{expected}"'):
            result = await self.mcp.ok("execute_script", args=[css, expected], script=(
                "const [sel, want] = arguments;"
                f" const end = Date.now() + {WAIT_MS};"
                " return (async () => {"
                "  while (Date.now() < end) {"
                "   const e = document.querySelector(sel);"
                "   if (e && e.textContent.trim() === want) return 'ok';"
                "   await new Promise(r => requestAnimationFrame(r));"
                "  }"
                "  const e = document.querySelector(sel);"
                "  return 'timeout: ' + (e ? e.textContent.trim() : 'no element');"
                " })();"))
            assert result.text == "ok", f'{css}: {result.text}, expected "{expected}"'


class LoginPage(McpPage):
    USERNAME = ("id", "username")
    PASSWORD = ("id", "password")
    SIGN_IN = ("css", "[data-testid=sign-in]")
    ERROR = "[data-testid=login-error]"

    async def open(self, path: str = "index.html") -> "LoginPage":
        with allure.step(f"Open {path}"):
            await self.go(path)
        return self

    async def sign_in(self, username: str, password: str) -> None:
        with allure.step(f'Sign in as "{username}"'):
            await self.type(*self.USERNAME, username)
            await self.type(*self.PASSWORD, password)
            await self.click(*self.SIGN_IN)

    async def wait_error(self, message: str) -> None:
        await self.wait_text(self.ERROR, message)


class BoardPage(McpPage):
    GREETING = "[data-testid=greeting]"
    NEW_TASK = ("id", "new-task")
    REMAINING = "[data-testid=remaining]"

    async def wait_loaded(self) -> "BoardPage":
        await self.wait_text(self.GREETING, "Signed in as demo")
        return self

    async def add(self, title: str) -> None:
        with allure.step(f'Add task "{title}"'):
            await self.type(*self.NEW_TASK, title + "\n")

    async def complete(self, title: str) -> None:
        with allure.step(f'Complete "{title}"'):
            await self.click("css", f'[aria-label="Complete {title}"]')

    async def task_count(self) -> int:
        return int(await self.script("return document.querySelectorAll('[data-testid=task]').length"))

    async def wait_remaining(self, text: str) -> None:
        await self.wait_text(self.REMAINING, text)


class CatalogPage(McpPage):
    SEARCH = ("id", "search")
    STATUS = "[data-testid=status]"

    async def wait_loaded(self) -> "CatalogPage":
        await self.wait_text(self.STATUS, "6 devices")
        return self

    async def search(self, text: str) -> None:
        with allure.step(f'Search for "{text}"'):
            await self.type(*self.SEARCH, text)

    async def wait_status(self, text: str) -> None:
        await self.wait_text(self.STATUS, text)
