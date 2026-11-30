"""Screen objects for ApiDemos over the Mobium command line. They own every
locator and command, so the tests read as steps on the app. Mobium waits on
its own (`mobium wait`) and scrolls to an element before it taps it."""

from __future__ import annotations

import allure

from mobium_cli import Mobium

PACKAGE = "io.appium.android.apis"


def row(label: str) -> str:
    return f'text="{label}"'


class Screen:
    def __init__(self, cli: Mobium):
        self.cli = cli


class HomeScreen(Screen):
    READY = row("Animation")
    CATEGORIES = ("Animation", "App", "Content")

    def launch_fresh(self) -> "HomeScreen":
        with allure.step("Launch ApiDemos fresh"):
            self.cli.run("terminate", PACKAGE)
            self.cli.run("launch", PACKAGE)
            self.cli.run("wait", self.READY)
        return self

    def elements(self) -> list[dict]:
        return self.cli.run("map")["elements"]

    def open(self, *rows: str) -> None:
        """Tap each row in turn; Mobium scrolls to rows below the fold."""
        for label in rows:
            with allure.step(f"Open {label}"):
                self.cli.run("tap", row(label))

    def tap_missing_button(self) -> None:
        """Tap a button ApiDemos does not have, to see how Mobium refuses it."""
        self.cli.run("tap", "testid=noSuchButton")


class ControlsScreen(Screen):
    EDIT = "testid=edit"
    CHECK = "testid=check1"

    def wait_shown(self) -> "ControlsScreen":
        self.cli.run("wait", self.EDIT)
        return self

    def fill_edit(self, text: str) -> None:
        with allure.step(f'Fill the field with "{text}"'):
            self.cli.run("fill", self.EDIT, text)
            self.cli.run("wait", self.EDIT, "--for", "value", "--text", text)

    def set_check(self, on: bool) -> None:
        with allure.step(f"Checkbox {'on' if on else 'off'}"):
            self.cli.run("set" if on else "unset", self.CHECK)
            self.cli.run("wait", self.CHECK, "--for", "checked" if on else "unchecked")


class AlertDialogsScreen(Screen):
    TWO_BUTTONS = "testid=two_buttons"
    OK = row("OK")

    def open_two_button_dialog(self) -> str:
        with allure.step("Open the OK/Cancel dialog"):
            self.cli.run("tap", self.TWO_BUTTONS)
            self.cli.run("wait", self.OK)
            return self.cli.run("text")["text"]

    def press_ok(self) -> None:
        with allure.step("Press OK"):
            self.cli.run("tap", self.OK)
            self.cli.run("wait", self.OK, "--for", "hidden")
            self.cli.run("wait", self.TWO_BUTTONS)
