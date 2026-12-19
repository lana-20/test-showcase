"""What Mobium itself promises a test: the device, refs, a screenshot, and a
refusal that says what to do next."""

import allure
import pytest
from mobium import MobiumError, NoSuchElementError

from conftest import adb
from screens.morphomarket import PACKAGE

pytestmark = [allure.epic("Mobium on Android"), allure.feature("Mobium client")]


def test_session_is_on_an_android_emulator(device):
    assert device.session.platform == "android"
    emulators = [d for d in device.devices() if d.platform == "android" and d.emulator]
    assert emulators, "no Android emulator listed by mobium devices"
    assert PACKAGE in adb("shell", "pm", "list", "packages", PACKAGE)


def test_map_lists_the_products_with_refs(catalog):
    elements = catalog.elements()
    locators = {e.locator for e in elements}
    for product in ("tee", "hoodie"):  # the first row
        assert f"testid=product_{product}" in locators, f"{product} not in {sorted(locators)}"
    assert all(e.ref.startswith("@e") for e in elements)


def test_missing_element_is_refused_with_a_remedy(catalog):
    with pytest.raises(NoSuchElementError) as err:
        catalog.tap_missing_button()
    assert isinstance(err.value, MobiumError)
    assert "noSuchButton" in str(err.value)


def test_screenshot_is_a_png(catalog):
    png = catalog.screenshot()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    allure.attach(png, name="catalog", attachment_type=allure.attachment_type.PNG)
