"""Mobium driving MobiumApp on an Android emulator through its Python client.
Screen objects (screens/mobiumapp.py) own the locators; each test has its own
Mobium session and a freshly launched app (conftest.py)."""

import allure
import pytest
from mobium import MobiumError, NoSuchElementError

from conftest import adb
from screens.mobiumapp import PACKAGE, PASSWORD, USER, HomeScreen

pytestmark = [allure.epic("Mobium on Android"), allure.feature("MobiumApp")]


def test_session_is_on_an_android_emulator(device):
    assert device.session.platform == "android"
    emulators = [d for d in device.devices() if d.platform == "android" and d.emulator]
    assert emulators, "no Android emulator listed by mobium devices"
    assert PACKAGE in adb("shell", "pm", "list", "packages", PACKAGE)


def test_map_lists_the_demos_with_refs(home):
    found = home.labels()
    for demo in HomeScreen.DEMOS:
        assert demo in found, f"{demo} not in {found}"
    assert all(ref.startswith("@e") for ref in home.refs())


def test_wrong_password_is_refused(login):
    login.sign_in(USER, "wrongpass")
    assert login.error() == "Incorrect username or password."


def test_sign_in_waits_for_the_welcome(login):
    login.sign_in(USER, PASSWORD)
    assert login.welcome() == "Welcome, mobium!"


def test_form_controls_report_their_state(form):
    form.expect_state("notify=false terms=false plan=free theme=light")
    form.set_check("termsCheck", True)
    form.choose_plan("pro")
    form.set_check("darkSwitch", True)
    form.expect_state("notify=false terms=true plan=pro theme=dark")
    form.set_check("termsCheck", False)
    form.expect_state("notify=false terms=false plan=pro theme=dark")


def test_two_button_dialog_is_read_and_answered(dialogs):
    assert dialogs.open_two_button_dialog().startswith("Discard changes?")
    dialogs.press("Discard")
    dialogs.expect_outcome("two-button: Discard")


def test_tap_scrolls_to_a_row_on_the_next_page(feed):
    feed.tap_row(25)
    feed.expect_tapped(25)


def test_missing_element_is_refused_with_a_remedy(home):
    with pytest.raises(NoSuchElementError) as err:
        home.tap_missing_button()
    assert isinstance(err.value, MobiumError)
    assert "noSuchButton" in str(err.value)


def test_screenshot_is_a_png(home):
    png = home.screenshot()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    allure.attach(png, name="home screen", attachment_type=allure.attachment_type.PNG)
