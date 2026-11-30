"""Screen objects for ApiDemos over Appium MCP tool calls. They own every
locator (accessibility ids and resource ids) and every tool call, so the app
tests read as steps on the app."""

from __future__ import annotations

import asyncio
import re
import time

import allure

from showcase_mcp import McpClient

APP_ID = "io.appium.android.apis"
_UUID = re.compile(r"elementId '([^']+)'")
# appium_get_text answers in a sentence: "Successfully got text <text> from element <id>."
_TEXT = re.compile(r"Successfully got text (.*) from element \S+\.$", re.S)


WAIT_S = 10
POLL_S = 0.25


class Screen:
    def __init__(self, mcp: McpClient):
        self.mcp = mcp

    async def find(self, strategy: str, selector: str) -> str:
        """The element's id, for the interaction tools. appium_find_element does
        not wait, so this is an explicit wait, like WebDriverWait: it asks again
        until the element is there or WAIT_S runs out."""
        with allure.step(f"Find {strategy}={selector}"):
            deadline = time.monotonic() + WAIT_S
            while True:
                found = await self.mcp.call("appium_find_element", strategy=strategy, selector=selector)
                if not found.is_error:
                    match = _UUID.search(found.text)
                    assert match, f"no element id in: {found.text}"
                    return match.group(1)
                if time.monotonic() > deadline:
                    raise AssertionError(f"{strategy}={selector} not found in {WAIT_S}s: {found.text}")
                await asyncio.sleep(POLL_S)

    async def tap(self, strategy: str, selector: str) -> None:
        await self.mcp.ok("appium_gesture", action="tap", elementUUID=await self.find(strategy, selector))

    async def text(self, strategy: str, selector: str) -> str:
        answer = (await self.mcp.ok("appium_get_text", elementUUID=await self.find(strategy, selector))).text
        match = _TEXT.search(answer)
        assert match, f"no text in: {answer}"
        return match.group(1)

    async def scroll_to(self, label: str) -> None:
        await self.mcp.ok("appium_gesture", action="scroll_to_element", strategy="accessibility id",
                          selector=label, direction="down")


class HomeScreen(Screen):
    CATEGORIES = ("Animation", "App", "Content")

    async def has_row(self, label: str) -> bool:
        return bool(await self.find("accessibility id", label))

    async def open(self, *rows: str) -> None:
        """Tap each row in turn, scrolling to it first if it is below the fold."""
        for row in rows:
            with allure.step(f"Open {row}"):
                await self.scroll_to(row)
                await self.tap("accessibility id", row)


class ControlsScreen(Screen):
    EDIT = f"{APP_ID}:id/edit"

    async def type_into_edit(self, text: str) -> None:
        with allure.step(f'Type "{text}"'):
            await self.mcp.ok("appium_set_value", elementUUID=await self.find("id", self.EDIT), text=text)

    async def edit_text(self) -> str:
        return await self.text("id", self.EDIT)


class AlertDialogsScreen(Screen):
    TWO_BUTTONS = f"{APP_ID}:id/two_buttons"
    TITLE = "android:id/alertTitle"  # this dialog's Lorem ipsum text is its title
    OK = "android:id/button1"

    async def open_two_button_dialog(self) -> str:
        with allure.step("Open the OK/Cancel dialog"):
            await self.tap("id", self.TWO_BUTTONS)
            return await self.text("id", self.TITLE)

    async def press_ok(self) -> None:
        with allure.step("Press OK"):
            await self.tap("id", self.OK)

    async def wait_dialog_closed(self) -> None:
        """Wait until the OK button is gone, the same way find() waits for one to appear."""
        with allure.step("Wait for the dialog to close"):
            deadline = time.monotonic() + WAIT_S
            while not (await self.mcp.call("appium_find_element", strategy="id", selector=self.OK)).is_error:
                assert time.monotonic() < deadline, f"the dialog is still open after {WAIT_S}s"
                await asyncio.sleep(POLL_S)
