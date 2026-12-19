"""Screen objects for MobiumApp over Mobium MCP tool calls. They own every
locator and tool call, so the app tests read as steps on the app. Each
MobiumApp screen reports its own outcome on a line of text; Mobium waits on
its own (app_wait_for) and scrolls to an element before it taps it."""

from __future__ import annotations

import time

import allure

from showcase_mcp import McpClient

PACKAGE = "dev.mobium.mobiumapp"
USER, PASSWORD = "mobium", "hunter2"


def tid(test_id: str) -> str:
    return f"testid={test_id}"


class Screen:
    def __init__(self, mcp: McpClient):
        self.mcp = mcp

    async def wait_for(self, target: str, **condition) -> str:
        return (await self.mcp.ok("app_wait_for", target=target, **condition)).text

    async def tap(self, target: str) -> None:
        await self.mcp.ok("app_tap", target=target)

    async def text_of(self, target: str) -> str:
        return (await self.mcp.ok("app_text", target=target)).text

    async def wait_text(self, target: str, text: str) -> None:
        await self.wait_for(target, condition="text", text=text)


class HomeScreen(Screen):
    READY = tid("title")
    # Above the fold: map lists what is on the screen.
    DEMOS = ("Login Demo", "Form Demo", "Dialog Demo")

    async def launch_fresh(self) -> "HomeScreen":
        with allure.step("Launch MobiumApp fresh"):
            await self.mcp.ok("app_terminate", app=PACKAGE)
            await self.mcp.ok("app_launch", app=PACKAGE)
            await self.wait_for(self.READY)
        return self

    # Android's "<app> isn't responding" dialog. The session's dialog rule
    # presses Wait when an action or a wait meets it, but map only reads, so a
    # map can show the dialog alone. A wait for the app can succeed under the
    # dialog, so press its Wait button here and map again. An error from the
    # press is not the verdict, the next map is: the dialog closes by itself when
    # the app recovers, and a tap can report failure while the app still hangs.
    NOT_RESPONDING_WAIT = tid("android:id/aerr_wait")
    # Its buttons in app_map's text, the part this client reads.
    NOT_RESPONDING_BUTTONS = (" Close app (button)", " Wait (button)")

    async def map_lines(self, timeout_s: float = 30) -> list[str]:
        """Maps the home screen, answering a not-responding dialog the map shows."""
        deadline = time.monotonic() + timeout_s
        while True:
            lines = (await self.mcp.ok("app_map")).text.splitlines()
            blocked = all(any(line.endswith(b) for line in lines) for b in self.NOT_RESPONDING_BUTTONS)
            if not blocked or time.monotonic() > deadline:
                return lines
            with allure.step("The map shows an \"isn't responding\" dialog: press Wait"):
                # call, not ok: an error here is not the verdict.
                await self.mcp.call("app_tap", target=self.NOT_RESPONDING_WAIT)
                await self.mcp.call("app_wait_for", target=self.READY)

    async def open(self, screen: str) -> None:
        """Open a demo by its key: login, form, dialogs, feed."""
        with allure.step(f"Open {screen}"):
            await self.tap(tid(screen + "Btn"))


class LoginScreen(Screen):
    USERNAME, PASSWORD, SUBMIT = tid("username"), tid("password"), tid("loginBtn")
    ERROR, WELCOME = tid("loginError"), tid("welcomeText")

    async def wait_shown(self) -> "LoginScreen":
        await self.wait_for(self.USERNAME)
        return self

    async def sign_in(self, username: str, password: str) -> None:
        with allure.step(f'Sign in as "{username}"'):
            await self.mcp.ok("app_fill", target=self.USERNAME, text=username)
            await self.mcp.ok("app_fill", target=self.PASSWORD, text=password)
            await self.tap(self.SUBMIT)

    async def error(self) -> str:
        await self.wait_for(self.ERROR)
        return await self.text_of(self.ERROR)

    async def welcome(self) -> str:
        """The sign-in takes a second; wait for the welcome, never sleep."""
        await self.wait_for(self.WELCOME)
        return await self.text_of(self.WELCOME)


class FormScreen(Screen):
    STATE = tid("formState")

    async def wait_shown(self) -> "FormScreen":
        await self.wait_for(self.STATE)
        return self

    async def set_check(self, test_id: str, on: bool) -> None:
        with allure.step(f"{test_id} {'on' if on else 'off'}"):
            # One idempotent tool for both states: app_set with value true or false.
            await self.mcp.ok("app_set", target=tid(test_id), value=on)

    async def choose_plan(self, plan: str) -> None:
        with allure.step(f"Plan: {plan}"):
            await self.tap(tid("plan" + plan.capitalize()))

    async def expect_state(self, state: str) -> None:
        await self.wait_text(self.STATE, state)


class DialogScreen(Screen):
    OUTCOME, TWO_BUTTONS = tid("dialogOutcome"), tid("twoButtonBtn")

    async def wait_shown(self) -> "DialogScreen":
        await self.wait_for(self.OUTCOME)
        return self

    async def open_two_button_dialog(self) -> str:
        """The dialog as app_alert reports it: its text and its buttons."""
        with allure.step("Open the two-button dialog"):
            await self.tap(self.TWO_BUTTONS)
            await self.wait_for('text="Discard"')
            return (await self.mcp.ok("app_alert")).text

    async def press(self, caption: str) -> None:
        with allure.step(f"Press {caption}"):
            await self.tap(f'text="{caption}"')

    async def expect_outcome(self, outcome: str) -> None:
        await self.wait_text(self.OUTCOME, outcome)


class FeedScreen(Screen):
    STATE = tid("feedState")

    async def wait_shown(self) -> "FeedScreen":
        await self.wait_for(tid("feedRow1"))
        return self

    async def tap_row(self, n: int) -> None:
        """A row below the fold, on a page not loaded yet: Mobium scrolls to it."""
        with allure.step(f"Tap row {n}"):
            await self.tap(tid(f"feedRow{n}"))

    async def expect_tapped(self, n: int) -> None:
        """feedState says which row was tapped, a moment after the tap."""
        await self.wait_text(self.STATE, f"tapped: Row {n}")
