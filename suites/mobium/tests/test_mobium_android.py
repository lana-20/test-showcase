"""Mobium driving ApiDemos on an Android emulator through its Python client.
Screen objects (screens/apidemos.py) own the locators; each test has its own
Mobium session (conftest.py)."""

import allure
import pytest
from mobium import MobiumError, NoSuchElementError

from conftest import adb
from screens.apidemos import PACKAGE, ControlsScreen, HomeScreen

pytestmark = [allure.epic("Mobium on Android"), allure.feature("ApiDemos")]


def test_session_is_on_an_android_emulator(device):
    assert device.session.platform == "android"
    emulators = [d for d in device.devices() if d.platform == "android" and d.emulator]
    assert emulators, "no Android emulator listed by mobium devices"
    assert PACKAGE in adb("shell", "pm", "list", "packages", PACKAGE)


def test_map_lists_the_home_categories_with_refs(home):
    found = home.labels()
    for category in HomeScreen.CATEGORIES:
        assert any(label.startswith(category) for label in found), f"{category} not in {found}"
    assert all(ref.startswith("@e") for ref in home.refs())


def test_tap_scrolls_to_off_screen_rows(home):
    # "Views" sits below the fold; tap scrolls to it before touching anything.
    home.navigate("Views", "Controls", "1. Light Theme")
    ControlsScreen(home.device, adb).wait_shown()


def test_fill_replaces_the_field_value(controls):
    controls.fill_edit("Mobium was here")
    controls.fill_edit("and replaced it")


def test_set_and_unset_a_checkbox(controls):
    controls.set_check(True)
    controls.set_check(False)


def test_map_diff_reports_what_a_tap_changed(controls):
    controls.map()
    controls.tap_toggle()
    diff = controls.map_diff()
    changed = [c for c in diff["changed"] if "toggle1" in c["after"].locator or c["after"].label in ("ON", "OFF")]
    assert changed, f"toggle change not in diff: {diff['changed']}"


def test_dialog_is_read_and_answered(alerts):
    alerts.open_two_button_dialog()
    assert "Lorem ipsum" in alerts.dialog_text()
    alerts.press_ok()


def test_missing_element_is_refused_with_a_remedy(home):
    with pytest.raises(NoSuchElementError) as err:
        home.tap_missing_button()
    assert isinstance(err.value, MobiumError)
    assert "noSuchButton" in str(err.value)


def test_screenshot_is_a_png(home):
    png = home.screenshot()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    allure.attach(png, name="home screen", attachment_type=allure.attachment_type.PNG)
