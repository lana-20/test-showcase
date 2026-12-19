"""Fixtures. Every test gets a mobilewright-cli session of its own, named after
the test, and ends with Morpho Market terminated. The CLI has no command that
closes a session: it is a file of refs in the test's own folder. Morpho Market
is installed once per run. The tests take turns, because one emulator runs one
app in front."""

from __future__ import annotations

import hashlib
import os
import pathlib
import sys

import allure
import pytest

# Waits for the emulator, and retries a session setup the device dropped (android_device.py).
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-common"))
import android_device  # noqa: E402

from mobilewright_cli import PACKAGE, MobilewrightCli, device_name  # noqa: E402
from screens.morphomarket import CatalogScreen  # noqa: E402

APK = pathlib.Path(os.environ.get("APP_PATH", "apps/MorphoMarket-android.apk")).resolve()


@pytest.fixture(scope="session")
def installed_store(tmp_path_factory) -> str:
    """Installs the store once per run. Returns the device's name."""
    assert APK.exists(), f"Morpho Market APK not found at {APK}; set APP_PATH"
    android_device.wait_until_ready()
    device = device_name()
    cli = MobilewrightCli("install", device, tmp_path_factory.mktemp("install"))
    android_device.setup("the install", lambda: cli.run("app-install", str(APK)))
    return device


@pytest.fixture
def mobilewright(installed_store, request, tmp_path):
    """This test's own session: started before the test, quit after it."""
    session = "t" + hashlib.sha1(request.node.nodeid.encode()).hexdigest()[:10]
    cli = MobilewrightCli(session, installed_store, tmp_path)
    with allure.step("Start the test's mobilewright-cli session"):
        android_device.wait_until_ready()
        # Once more only if the device dropped while the session started.
        android_device.setup("the session start", lambda: cli.run("apps"))
    try:
        yield cli
        rep = getattr(request.node, "rep_call", None)
        if rep is not None and rep.failed:
            try:
                shot = tmp_path / "failure.png"
                cli.run("screenshot", "-o", str(shot))
                allure.attach.file(str(shot), name="screenshot on failure", attachment_type=allure.attachment_type.PNG)
                cli.run("snapshot")
            except Exception as exc:
                allure.attach(repr(exc), name="screenshot unavailable", attachment_type=allure.attachment_type.TEXT)
    finally:
        with allure.step("Quit the test's mobilewright-cli session"):
            cli.run("terminate", PACKAGE)


@pytest.fixture
def catalog(mobilewright):
    """Morpho Market's catalog, launched with its data cleared."""
    return CatalogScreen(mobilewright).launch_fresh()


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, "rep_" + rep.when, rep)
