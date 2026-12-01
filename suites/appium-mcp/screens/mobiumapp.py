"""Screen objects for MobiumApp over Appium MCP tool calls. They own every
locator and tool call, so the app tests read as steps on the app.

MobiumApp's testIDs reach Android as bare resource-ids ("loginBtn"), which
Appium's id strategy does not find (it looks for "<package>:id/loginBtn"), so
elements are found with UiAutomator's resourceId(). appium_find_element does
not wait, so find() and wait_text() ask again until a deadline, like
WebDriverWait."""

from __future__ import annotations

import asyncio
import re
import time

import allure

from appium_mcp import answer_not_responding
from showcase_mcp import McpClient

USER, PASSWORD = "mobium", "hunter2"
WAIT_S = 10
POLL_S = 0.25
# Reaching a row on the feed's next page: the page arrives 2.5 s after the
# list reaches its end, and each scroll_to_element call is several swipes,
# about 5 s on a CI emulator.
FEED_WAIT_S = 30

_UUID = re.compile(r"elementId '([^']+)'")
# appium_get_text answers in a sentence: "Successfully got text <text> from element <id>."
_TEXT = re.compile(r"Successfully got text (.*) from element \S+\.$", re.S)


def rid(resource_id: str) -> tuple[str, str]:
    return "-android uiautomator", f'new UiSelector().resourceId("{resource_id}")'


def label(accessibility_label: str) -> tuple[str, str]:
    return "accessibility id", accessibility_label


class Screen:
    def __init__(self, mcp: McpClient):
        self.mcp = mcp

    async def find(self, locator: tuple[str, str]) -> str:
        strategy, selector = locator
        with allure.step(f"Find {selector}"):
            deadline = time.monotonic() + WAIT_S
            while True:
                found = await self.mcp.call("appium_find_element", strategy=strategy, selector=selector)
                if not found.is_error:
                    match = _UUID.search(found.text)
                    assert match, f"no element id in: {found.text}"
                    return match.group(1)
                if time.monotonic() > deadline:
                    raise AssertionError(f"{selector} not found in {WAIT_S}s: {found.text}")
                # A not-responding dialog over the app hides everything under it.
                await answer_not_responding(self.mcp)
                await asyncio.sleep(POLL_S)

    async def tap(self, locator: tuple[str, str]) -> None:
        await self.mcp.ok("appium_gesture", action="tap", elementUUID=await self.find(locator))

    async def scroll_to(self, locator: tuple[str, str]) -> None:
        """Appium does not scroll to a target on its own: scroll the list down until it is there."""
        strategy, selector = locator
        await answer_not_responding(self.mcp)
        await self.mcp.ok("appium_gesture", action="scroll_to_element", strategy=strategy,
                          selector=selector, direction="down")

    async def text(self, locator: tuple[str, str]) -> str:
        answer = (await self.mcp.ok("appium_get_text", elementUUID=await self.find(locator))).text
        match = _TEXT.search(answer)
        assert match, f"no text in: {answer}"
        return match.group(1)

    async def type(self, locator: tuple[str, str], text: str) -> None:
        await self.mcp.ok("appium_set_value", elementUUID=await self.find(locator), text=text)

    async def wait_text(self, locator: tuple[str, str], expected: str) -> None:
        """Wait until the element's text holds `expected`, the way find() waits."""
        with allure.step(f'Wait for {locator[1]} to read "{expected}"'):
            deadline = time.monotonic() + WAIT_S
            while expected not in (got := await self.text(locator)):
                assert time.monotonic() < deadline, f'{locator[1]} reads "{got}", not "{expected}", after {WAIT_S}s'
                await asyncio.sleep(POLL_S)


class HomeScreen(Screen):
    DEMOS = ("Login Demo", "Form Demo", "Dialog Demo")
    TITLE = rid("title")

    async def has_demo(self, name: str) -> bool:
        return bool(await self.find(label(name)))

    async def open(self, screen: str) -> None:
        """Open a demo by its key: login, form, dialogs, feed."""
        with allure.step(f"Open {screen}"):
            # scroll_to only scrolls down. Before the list is drawn it misses
            # rows near the top, then scrolls past them.
            await self.find(self.TITLE)
            await self.scroll_to(rid(screen + "Btn"))
            await self.tap(rid(screen + "Btn"))


class LoginScreen(Screen):
    USERNAME, PASSWORD, SUBMIT = rid("username"), rid("password"), rid("loginBtn")
    ERROR, WELCOME = rid("loginError"), rid("welcomeText")

    async def sign_in(self, username: str, password: str) -> None:
        with allure.step(f'Sign in as "{username}"'):
            await self.type(self.USERNAME, username)
            await self.type(self.PASSWORD, password)
            await self.tap(self.SUBMIT)

    async def error(self) -> str:
        return await self.text(self.ERROR)

    async def welcome(self) -> str:
        """The sign-in takes a second; find() waits for the welcome."""
        return await self.text(self.WELCOME)


class FormScreen(Screen):
    STATE = rid("formState")

    async def toggle(self, test_id: str) -> None:
        """Appium has no checkbox state to set, so a control is tapped and the
        app's formState line says what it became."""
        with allure.step(f"Tap {test_id}"):
            await self.tap(rid(test_id))

    async def expect_state(self, state: str) -> None:
        await self.wait_text(self.STATE, state)


class DialogScreen(Screen):
    OUTCOME, TWO_BUTTONS = rid("dialogOutcome"), rid("twoButtonBtn")
    MESSAGE, DISCARD = rid("android:id/message"), rid("android:id/button1")

    async def open_two_button_dialog(self) -> str:
        with allure.step("Open the two-button dialog"):
            await self.tap(self.TWO_BUTTONS)
            return await self.text(self.MESSAGE)

    async def discard(self) -> None:
        with allure.step("Press Discard"):
            await self.tap(self.DISCARD)

    async def expect_outcome(self, outcome: str) -> None:
        await self.wait_text(self.OUTCOME, outcome)


class FeedScreen(Screen):
    STATE = rid("feedState")

    async def tap_row(self, n: int) -> None:
        """A row below the fold, on a page not loaded yet. scroll_to_element
        stops at the end of the rows loaded so far ("page source did not
        change"), while the next page is still 2.5 s away, so it is asked
        again until the row is there or FEED_WAIT_S pass."""
        row = rid(f"feedRow{n}")
        with allure.step(f"Scroll to row {n} and tap it"):
            deadline = time.monotonic() + FEED_WAIT_S
            while True:
                strategy, selector = row
                await answer_not_responding(self.mcp)
                scrolled = await self.mcp.call("appium_gesture", action="scroll_to_element", strategy=strategy,
                                               selector=selector, direction="down")
                if not scrolled.is_error:
                    break
                if time.monotonic() > deadline:
                    state = await self.text(self.STATE)
                    raise AssertionError(f"row {n} not reached in {FEED_WAIT_S}s, feedState reads {state!r}: {scrolled.text}")
                await asyncio.sleep(POLL_S)
            await self.tap(row)

    async def expect_tapped(self, n: int) -> None:
        await self.wait_text(self.STATE, f"tapped: Row {n}")
