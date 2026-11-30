"""Screen objects for MobiumApp over the Mobium command line. They own every
locator and command, so the tests read as steps on the app. Each MobiumApp
screen reports its own outcome on a line of text, and Mobium waits on its own
(`mobium wait`) and scrolls to an element before it taps it."""

from __future__ import annotations

import time

import allure

from mobium_cli import Mobium

PACKAGE = "dev.mobium.mobiumapp"
USER, PASSWORD = "mobium", "hunter2"


def tid(test_id: str) -> str:
    return f"testid={test_id}"


class Screen:
    def __init__(self, cli: Mobium):
        self.cli = cli

    def wait_text(self, target: str, text: str) -> None:
        self.cli.run("wait", target, "--for", "text", "--text", text)

    def text_of(self, target: str) -> str:
        return self.cli.run("text", target)["text"]


class HomeScreen(Screen):
    READY = tid("title")
    # Above the fold: map lists what is on the screen.
    DEMOS = ("Login Demo", "Form Demo", "Dialog Demo")

    def launch_fresh(self) -> "HomeScreen":
        with allure.step("Launch MobiumApp fresh"):
            self.cli.run("terminate", PACKAGE)
            self.cli.run("launch", PACKAGE)
            self.cli.run("wait", self.READY)
        return self

    # Android's "<app> isn't responding" dialog. The session's dialog rule
    # presses Wait when an action or a wait meets it, but a wait for the app
    # succeeds under the dialog and map only reads, so a map can show the
    # dialog alone. Then press its Wait button here and map again.
    NOT_RESPONDING_WAIT = "android:id/aerr_wait"

    def elements(self, timeout_s: float = 30) -> list[dict]:
        """Maps the home screen, answering a not-responding dialog the map shows."""
        deadline = time.monotonic() + timeout_s
        while True:
            elements = self.cli.run("map")["elements"]
            ids = {e.get("locator", {}).get("value") for e in elements}
            if self.NOT_RESPONDING_WAIT not in ids or time.monotonic() > deadline:
                return elements
            with allure.step("The map shows an \"isn't responding\" dialog: press Wait"):
                self.cli.run("tap", f"testid={self.NOT_RESPONDING_WAIT}")
                self.cli.run("wait", self.READY)

    def open(self, screen: str) -> None:
        """Open a demo by its key: login, form, dialogs, feed."""
        with allure.step(f"Open {screen}"):
            self.cli.run("tap", tid(screen + "Btn"))

    def tap_missing_button(self) -> None:
        """Tap a button MobiumApp does not have, to see how Mobium refuses it."""
        self.cli.run("tap", tid("noSuchButton"))


class LoginScreen(Screen):
    USERNAME, PASSWORD, SUBMIT = tid("username"), tid("password"), tid("loginBtn")
    ERROR, WELCOME = tid("loginError"), tid("welcomeText")

    def wait_shown(self) -> "LoginScreen":
        self.cli.run("wait", self.USERNAME)
        return self

    def sign_in(self, username: str, password: str) -> None:
        with allure.step(f'Sign in as "{username}"'):
            self.cli.run("fill", self.USERNAME, username)
            self.cli.run("fill", self.PASSWORD, password)
            self.cli.run("tap", self.SUBMIT)

    def error(self) -> str:
        self.cli.run("wait", self.ERROR)
        return self.text_of(self.ERROR)

    def welcome(self) -> str:
        """The sign-in takes a second; wait for the welcome, never sleep."""
        self.cli.run("wait", self.WELCOME)
        return self.text_of(self.WELCOME)


class FormScreen(Screen):
    STATE = tid("formState")

    def wait_shown(self) -> "FormScreen":
        self.cli.run("wait", self.STATE)
        return self

    def set_check(self, test_id: str, on: bool) -> None:
        with allure.step(f"{test_id} {'on' if on else 'off'}"):
            self.cli.run("set" if on else "unset", tid(test_id))

    def choose_plan(self, plan: str) -> None:
        with allure.step(f"Plan: {plan}"):
            self.cli.run("tap", tid("plan" + plan.capitalize()))

    def expect_state(self, state: str) -> None:
        self.wait_text(self.STATE, state)


class DialogScreen(Screen):
    OUTCOME, TWO_BUTTONS = tid("dialogOutcome"), tid("twoButtonBtn")

    def wait_shown(self) -> "DialogScreen":
        self.cli.run("wait", self.OUTCOME)
        return self

    def open_two_button_dialog(self) -> str:
        with allure.step("Open the two-button dialog"):
            self.cli.run("tap", self.TWO_BUTTONS)
            self.cli.run("wait", 'text="Discard"')
            return self.cli.run("alert")["text"]

    def press(self, caption: str) -> None:
        with allure.step(f"Press {caption}"):
            self.cli.run("tap", f'text="{caption}"')

    def expect_outcome(self, outcome: str) -> None:
        self.wait_text(self.OUTCOME, outcome)


class FeedScreen(Screen):
    STATE = tid("feedState")

    def wait_shown(self) -> "FeedScreen":
        self.cli.run("wait", tid("feedRow1"))
        return self

    def tap_row(self, n: int) -> None:
        """A row below the fold, on a page not loaded yet: Mobium scrolls to it."""
        with allure.step(f"Tap row {n}"):
            self.cli.run("tap", tid(f"feedRow{n}"))

    def expect_tapped(self, n: int) -> None:
        """feedState says which row was tapped, a moment after the tap."""
        self.wait_text(self.STATE, f"tapped: Row {n}")
