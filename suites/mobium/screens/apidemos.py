"""Screen objects for ApiDemos. They own every Mobium locator and the
activity names, so the tests read as steps on the app."""

from __future__ import annotations

import allure

PACKAGE = "io.appium.android.apis"


class Screen:
    def __init__(self, device, adb):
        self.device = device
        self._adb = adb

    def open_activity(self, activity: str, ready: str):
        with allure.step(f"Open {activity}"):
            self._adb("shell", "am", "start", "-W", "-n", f"{PACKAGE}/{activity}")
            self.device.wait_for(ready)
        return self


class HomeScreen(Screen):
    READY = 'text="Animation"'
    CATEGORIES = ("Animation", "App", "Content")

    def wait_shown(self) -> "HomeScreen":
        self.device.wait_for(self.READY)
        return self

    def labels(self) -> list[str]:
        return [e.label for e in self.device.map()]

    def refs(self) -> list[str]:
        return [e.ref for e in self.device.map()]

    def navigate(self, *rows: str) -> None:
        """Tap each row in turn; Mobium scrolls to rows below the fold."""
        for row in rows:
            self.device.tap(f'text="{row}"')

    def tap_missing_button(self) -> None:
        """Tap a button ApiDemos does not have, to see how Mobium refuses it."""
        self.device.tap("testid=noSuchButton")

    def screenshot(self) -> bytes:
        return self.device.screenshot()


class ControlsScreen(Screen):
    ACTIVITY = ".view.Controls1"
    EDIT = "testid=edit"
    CHECK = "testid=check1"
    TOGGLE = "testid=toggle1"

    def open(self) -> "ControlsScreen":
        return self.open_activity(self.ACTIVITY, self.EDIT)

    def wait_shown(self) -> "ControlsScreen":
        self.device.wait_for(self.EDIT)
        return self

    def fill_edit(self, text: str) -> None:
        self.device.fill(self.EDIT, text)
        self.device.wait_for(self.EDIT, condition="value", text=text)

    def set_check(self, on: bool) -> None:
        if on:
            self.device.set(self.CHECK)
            self.device.wait_for(self.CHECK, condition="checked")
        else:
            self.device.unset(self.CHECK)
            self.device.wait_for(self.CHECK, condition="unchecked")

    def map(self):
        return self.device.map()

    def tap_toggle(self) -> None:
        self.device.tap(self.TOGGLE)
        self.device.wait_for(self.TOGGLE, condition="checked")

    def map_diff(self):
        return self.device.map_diff()


class AlertDialogsScreen(Screen):
    ACTIVITY = ".app.AlertDialogSamples"
    TWO_BUTTONS = "testid=two_buttons"
    OK = 'text="OK"'

    def open(self) -> "AlertDialogsScreen":
        return self.open_activity(self.ACTIVITY, self.TWO_BUTTONS)

    def open_two_button_dialog(self) -> None:
        self.device.tap(self.TWO_BUTTONS)
        self.device.wait_for(self.OK)

    def dialog_text(self) -> str:
        return self.device.text()

    def press_ok(self) -> None:
        self.device.tap(self.OK)
        self.device.wait_for(self.OK, condition="hidden")
        self.device.wait_for(self.TWO_BUTTONS)
