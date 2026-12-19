"""Screen objects for MobiumApp, the app under test. They own every locator,
so the tests read as steps on the app. Each MobiumApp screen reports its own
outcome on a line of text (formState, dialogOutcome, feedState), and the
tests assert on that line."""

from __future__ import annotations

import time
from contextlib import suppress

import allure
from mobium import MobiumError

PACKAGE = "dev.mobium.mobiumapp"
USER, PASSWORD = "mobium", "hunter2"


def tid(test_id: str) -> str:
    return f"testid={test_id}"


class Screen:
    def __init__(self, device):
        self.device = device

    def wait_text(self, target: str, text: str) -> None:
        self.device.wait_for(target, condition="text", text=text)

    def text_of(self, target: str) -> str:
        return self.device.text(target)


class HomeScreen(Screen):
    READY = tid("title")
    # Above the fold: map lists what is on the screen.
    DEMOS = ("Login Demo", "Form Demo", "Dialog Demo")

    def wait_shown(self) -> "HomeScreen":
        self.device.wait_for(self.READY)
        return self

    # Android's "<app> isn't responding" dialog. The session's dialog rule
    # presses Wait when an action or a wait meets it, but map only reads, so a
    # map can show the dialog alone. A wait for the app can succeed under the
    # dialog, so press its Wait button here and map again. An error from the
    # press is not the verdict, the next map is: the dialog closes by itself when
    # the app recovers, and a tap can report failure while the app still hangs.
    NOT_RESPONDING_WAIT = tid("android:id/aerr_wait")

    def elements(self, timeout_s: float = 30) -> list:
        """Maps the home screen, answering a not-responding dialog the map shows."""
        deadline = time.monotonic() + timeout_s
        while True:
            elements = self.device.map()
            if self.NOT_RESPONDING_WAIT not in {e.locator for e in elements} or time.monotonic() > deadline:
                return elements
            with allure.step("The map shows an \"isn't responding\" dialog: press Wait"):
                with suppress(MobiumError):
                    self.device.tap(self.NOT_RESPONDING_WAIT)
                with suppress(MobiumError):
                    self.wait_shown()

    def labels(self) -> list[str]:
        return [e.label for e in self.elements()]

    def refs(self) -> list[str]:
        return [e.ref for e in self.elements()]

    def open(self, screen: str) -> None:
        """Open a demo by its key: login, form, dialogs, feed."""
        with allure.step(f"Open {screen}"):
            self.device.tap(tid(screen + "Btn"))

    def tap_missing_button(self) -> None:
        """Tap a button MobiumApp does not have, to see how Mobium refuses it."""
        self.device.tap(tid("noSuchButton"))

    def screenshot(self) -> bytes:
        return self.device.screenshot()


class LoginScreen(Screen):
    USERNAME, PASSWORD, SUBMIT = tid("username"), tid("password"), tid("loginBtn")
    ERROR, WELCOME = tid("loginError"), tid("welcomeText")

    def wait_shown(self) -> "LoginScreen":
        self.device.wait_for(self.USERNAME)
        return self

    def sign_in(self, username: str, password: str) -> None:
        with allure.step(f'Sign in as "{username}"'):
            self.device.fill(self.USERNAME, username)
            self.device.fill(self.PASSWORD, password)
            self.device.tap(self.SUBMIT)

    def error(self) -> str:
        self.device.wait_for(self.ERROR)
        return self.text_of(self.ERROR)

    def welcome(self) -> str:
        """The sign-in takes a second; wait for the welcome, never sleep."""
        self.device.wait_for(self.WELCOME)
        return self.text_of(self.WELCOME)


class FormScreen(Screen):
    STATE = tid("formState")

    def wait_shown(self) -> "FormScreen":
        self.device.wait_for(self.STATE)
        return self

    def set_check(self, test_id: str, on: bool) -> None:
        with allure.step(f"{test_id} {'on' if on else 'off'}"):
            self.device.set(tid(test_id), on)

    def choose_plan(self, plan: str) -> None:
        with allure.step(f"Plan: {plan}"):
            self.device.tap(tid("plan" + plan.capitalize()))

    def expect_state(self, state: str) -> None:
        self.wait_text(self.STATE, state)


class DialogScreen(Screen):
    OUTCOME, TWO_BUTTONS = tid("dialogOutcome"), tid("twoButtonBtn")

    def wait_shown(self) -> "DialogScreen":
        self.device.wait_for(self.OUTCOME)
        return self

    def open_two_button_dialog(self) -> str:
        with allure.step("Open the two-button dialog"):
            self.device.tap(self.TWO_BUTTONS)
            self.device.wait_for('text="Discard"')
            return self.device.alert()

    def press(self, caption: str) -> None:
        with allure.step(f"Press {caption}"):
            self.device.tap(f'text="{caption}"')

    def expect_outcome(self, outcome: str) -> None:
        self.wait_text(self.OUTCOME, outcome)


class FeedScreen(Screen):
    STATE = tid("feedState")

    def wait_shown(self) -> "FeedScreen":
        self.device.wait_for(tid("feedRow1"))
        return self

    def tap_row(self, n: int) -> None:
        """A row below the fold, on a page not loaded yet: Mobium scrolls to it."""
        with allure.step(f"Tap row {n}"):
            self.device.tap(tid(f"feedRow{n}"))

    def expect_tapped(self, n: int) -> None:
        """feedState says which row was tapped, a moment after the tap."""
        self.device.wait_for(self.STATE, condition="text", text=f"tapped: Row {n}")
