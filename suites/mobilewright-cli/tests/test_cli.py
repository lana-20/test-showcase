"""What the command line itself promises a script or an agent: refs, exit codes
with a message, and files written where it was told."""

import allure
import pytest

from mobilewright_cli import CliError

pytestmark = [allure.epic("Mobilewright CLI"), allure.feature("Command line")]


def test_find_gives_refs_for_the_products(catalog):
    for product in ("tee", "hoodie"):  # the first row
        refs = catalog.refs(f"product_{product}")
        assert len(refs) == 1 and refs[0].startswith("e"), f"{product}: {refs}"


def test_failed_expectation_exits_non_zero_with_a_message(catalog):
    with pytest.raises(CliError) as err:
        catalog.expect_missing_button()
    assert err.value.exit_code == 1
    assert "visible" in err.value.message


def test_unknown_ref_is_refused(catalog):
    with pytest.raises(CliError) as err:
        catalog.tap_missing_button()
    assert err.value.exit_code == 1
    assert "e9999" in err.value.message


def test_screenshot_writes_a_png(catalog, tmp_path):
    out = tmp_path / "catalog.png"
    catalog.screenshot(str(out))
    png = out.read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    allure.attach(png, name="catalog", attachment_type=allure.attachment_type.PNG)
