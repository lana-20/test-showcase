import allure
import pytest

from pages.board import BoardPage
from pages.login import DEMO_USER, LoginPage

pytestmark = [allure.epic("Tidepool web app"), allure.feature("Sign in")]


@pytest.mark.smoke
def test_valid_credentials_open_the_board(vibe, base_url):
    LoginPage(vibe, base_url).open().sign_in(*DEMO_USER)
    board = BoardPage(vibe, base_url).wait_loaded()
    board.wait_text("greeting", "Signed in as demo")


def test_wrong_password_is_rejected(vibe, base_url):
    login = LoginPage(vibe, base_url).open()
    login.sign_in("demo", "nope")
    assert login.error_text() == "Wrong username or password."
    assert login.is_shown()


def test_protected_page_redirects_and_returns(vibe, base_url):
    login = LoginPage(vibe, base_url).open()
    login.follow_link_to("board.html")
    login.wait_redirected("board.html").sign_in(*DEMO_USER)
    BoardPage(vibe, base_url).wait_loaded()
