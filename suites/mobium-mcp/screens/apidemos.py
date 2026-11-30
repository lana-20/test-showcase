"""Screen objects for ApiDemos over Mobium MCP tool calls. They own every
locator and tool call, so the app tests read as steps on the app. Mobium waits
on its own (app_wait_for) and scrolls to an element before it taps it."""

from __future__ import annotations

import allure

from showcase_mcp import McpClient

PACKAGE = "io.appium.android.apis"


def row(label: str) -> str:
    return f'text="{label}"'


class Screen:
    def __init__(self, mcp: McpClient):
        self.mcp = mcp

    async def wait_for(self, target: str, **condition) -> str:
        return (await self.mcp.ok("app_wait_for", target=target, **condition)).text

    async def tap(self, target: str) -> None:
        await self.mcp.ok("app_tap", target=target)


class HomeScreen(Screen):
    READY = row("Animation")
    CATEGORIES = ("Animation", "App", "Content")

    async def launch_fresh(self) -> "HomeScreen":
        with allure.step("Launch ApiDemos fresh"):
            await self.mcp.ok("app_terminate", app=PACKAGE)
            await self.mcp.ok("app_launch", app=PACKAGE)
            await self.wait_for(self.READY)
        return self

    async def map_lines(self) -> list[str]:
        return (await self.mcp.ok("app_map")).text.splitlines()

    async def open(self, *rows: str) -> None:
        """Tap each row in turn; Mobium scrolls to rows below the fold."""
        for label in rows:
            with allure.step(f"Open {label}"):
                await self.tap(row(label))


class ControlsScreen(Screen):
    EDIT = "testid=edit"
    CHECK = "testid=check1"

    async def wait_shown(self) -> "ControlsScreen":
        await self.wait_for(self.EDIT)
        return self

    async def fill_edit(self, text: str) -> None:
        with allure.step(f'Fill the field with "{text}"'):
            await self.mcp.ok("app_fill", target=self.EDIT, text=text)
            await self.wait_for(self.EDIT, condition="value", text=text)

    async def set_check(self, on: bool) -> None:
        with allure.step(f"Checkbox {'on' if on else 'off'}"):
            # One idempotent tool for both states: app_set with value true or false.
            await self.mcp.ok("app_set", target=self.CHECK, value=on)
            await self.wait_for(self.CHECK, condition="checked" if on else "unchecked")


class AlertDialogsScreen(Screen):
    TWO_BUTTONS = "testid=two_buttons"
    OK = row("OK")

    async def open_two_button_dialog(self) -> str:
        with allure.step("Open the OK/Cancel dialog"):
            await self.tap(self.TWO_BUTTONS)
            await self.wait_for(self.OK)
            return (await self.mcp.ok("app_text")).text

    async def press_ok(self) -> None:
        with allure.step("Press OK"):
            await self.tap(self.OK)
            await self.wait_for(self.OK, condition="hidden")
            await self.wait_for(self.TWO_BUTTONS)
