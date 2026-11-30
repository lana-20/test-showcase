"""Drive MobiumApp through the Mobium command line, with no model involved.
Screen objects (screens/mobiumapp.py) own every locator and command. Each test
starts and ends its own Mobium session (conftest.py) and launches MobiumApp
fresh."""

import pathlib

import allure
import pytest

from mobium_cli import CliError
from screens.mobiumapp import PASSWORD, USER, DialogScreen, FeedScreen, FormScreen, HomeScreen, LoginScreen

pytestmark = [allure.epic("Mobium CLI"), allure.feature("MobiumApp")]


def open_screen(mobium, key, screen):
    HomeScreen(mobium).launch_fresh().open(key)
    return screen(mobium).wait_shown()


def test_map_lists_the_demos_with_refs(mobium):
    elements = HomeScreen(mobium).launch_fresh().elements()
    labels = [e["label"] for e in elements]
    for demo in HomeScreen.DEMOS:
        assert demo in labels, f"{demo} not in {labels}"
    assert all(e["ref"].startswith("@e") for e in elements)


def test_wrong_password_is_refused(mobium):
    login = open_screen(mobium, "login", LoginScreen)
    login.sign_in(USER, "wrongpass")
    assert login.error() == "Incorrect username or password."


def test_sign_in_waits_for_the_welcome(mobium):
    login = open_screen(mobium, "login", LoginScreen)
    login.sign_in(USER, PASSWORD)
    assert login.welcome() == "Welcome, mobium!"


def test_form_controls_report_their_state(mobium):
    form = open_screen(mobium, "form", FormScreen)
    form.expect_state("notify=false terms=false plan=free theme=light")
    form.set_check("termsCheck", True)
    form.choose_plan("pro")
    form.set_check("darkSwitch", True)
    form.expect_state("notify=false terms=true plan=pro theme=dark")
    form.set_check("termsCheck", False)
    form.expect_state("notify=false terms=false plan=pro theme=dark")


def test_two_button_dialog_is_read_and_answered(mobium):
    dialogs = open_screen(mobium, "dialogs", DialogScreen)
    assert dialogs.open_two_button_dialog().startswith("Discard changes?")
    dialogs.press("Discard")
    dialogs.expect_outcome("two-button: Discard")


def test_tap_scrolls_to_a_row_on_the_next_page(mobium):
    feed = open_screen(mobium, "feed", FeedScreen)
    feed.tap_row(25)
    feed.expect_tapped(25)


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
