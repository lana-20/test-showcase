"""Drive ApiDemos through the Mobium command line, with no model involved.
Screen objects (screens/apidemos.py) own every locator and command. Each test
starts and ends its own Mobium session (conftest.py) and launches ApiDemos
fresh."""

import pathlib

import allure
import pytest

from mobium_cli import CliError
from screens.apidemos import AlertDialogsScreen, ControlsScreen, HomeScreen

pytestmark = [allure.epic("Mobium CLI"), allure.feature("ApiDemos")]


def test_map_lists_the_home_categories_with_refs(mobium):
    elements = HomeScreen(mobium).launch_fresh().elements()
    labels = [e["label"] for e in elements]
    for category in HomeScreen.CATEGORIES:
        assert category in labels, f"{category} not in {labels}"
    assert all(e["ref"].startswith("@e") for e in elements)


def test_tap_scrolls_to_views_and_fill_replaces_the_value(mobium):
    HomeScreen(mobium).launch_fresh().open("Views", "Controls", "1. Light Theme")
    controls = ControlsScreen(mobium).wait_shown()
    controls.fill_edit("Mobium CLI was here")
    controls.fill_edit("and replaced it")


def test_set_and_unset_a_checkbox(mobium):
    HomeScreen(mobium).launch_fresh().open("Views", "Controls", "1. Light Theme")
    controls = ControlsScreen(mobium).wait_shown()
    controls.set_check(True)
    controls.set_check(False)


def test_dialog_is_read_and_answered(mobium):
    HomeScreen(mobium).launch_fresh().open("App", "Alert Dialogs")
    dialogs = AlertDialogsScreen(mobium)
    assert "Lorem ipsum" in dialogs.open_two_button_dialog()
    dialogs.press_ok()


def test_missing_element_exits_non_zero_with_a_named_error(mobium):
    home = HomeScreen(mobium).launch_fresh()
    with pytest.raises(CliError) as err:
        home.tap_missing_button()
    assert err.value.exit_code != 0
    assert err.value.code == "no_such_element"
    assert "noSuchButton" in err.value.message


def test_screenshot_writes_a_png(mobium, tmp_path):
    HomeScreen(mobium).launch_fresh()
    out = tmp_path / "home.png"
    mobium.run("screenshot", "-o", str(out))
    png = pathlib.Path(out).read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    allure.attach(png, name="home screen", attachment_type=allure.attachment_type.PNG)
