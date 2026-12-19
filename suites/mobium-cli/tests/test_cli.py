"""What the command line itself promises a script or an agent: refs, exit codes
with a named error, and files written where it was told."""

import pathlib

import allure
import pytest

from mobium_cli import CliError

pytestmark = [allure.epic("Mobium CLI"), allure.feature("Command line")]


def test_map_lists_the_products_with_refs(catalog):
    elements = catalog.elements()
    ids = {e["locator"]["value"] for e in elements}
    for product in ("tee", "hoodie"):  # the first row
        assert f"product_{product}" in ids, f"{product} not in {sorted(ids)}"
    assert all(e["ref"].startswith("@e") for e in elements)


def test_missing_element_exits_non_zero_with_a_named_error(catalog):
    with pytest.raises(CliError) as err:
        catalog.tap_missing_button()
    assert err.value.exit_code != 0
    assert err.value.code == "no_such_element"
    assert "noSuchButton" in err.value.message


def test_screenshot_writes_a_png(catalog, tmp_path):
    out = tmp_path / "catalog.png"
    catalog.screenshot(str(out))
    png = pathlib.Path(out).read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    allure.attach(png, name="catalog", attachment_type=allure.attachment_type.PNG)
