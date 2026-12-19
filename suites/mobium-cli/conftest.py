"""Fixtures. Every test starts its own Mobium session from the command line
(`mobium session start`) and ends it (`mobium session end`), then checks that
no session is left open. Morpho Market is installed once per run. The tests take
turns, because one emulator runs one app in front."""

from __future__ import annotations

import os
import pathlib
import sys

import allure
import pytest

from mobium_cli import Mobium

# Waits for the emulator, and retries a session setup the device dropped (android_device.py).
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-common"))
import android_device  # noqa: E402

from screens.morphomarket import CatalogScreen  # noqa: E402

APK = pathlib.Path(os.environ.get("APP_PATH", "apps/MorphoMarket-android.apk")).resolve()


@pytest.fixture(scope="session")
def installed_apk():
    assert APK.exists(), f"Morpho Market APK not found at {APK}; set APP_PATH"
    cli = Mobium()
    with allure.step(f"Prepare the device: install {APK.name}"):
        android_device.wait_until_ready()
        android_device.setup("the Mobium session start", lambda: cli.run("session", "start"))
        try:
            cli.run("install", str(APK))
        finally:
            cli.run("session", "end")
    return APK


@pytest.fixture
def mobium(installed_apk, request):
    """This test's own Mobium session: started before the test, ended after it."""
    cli = Mobium()
    with allure.step("Start the test's Mobium session"):
        android_device.wait_until_ready()
        # Once more only if the device dropped while the session started.
        android_device.setup("the Mobium session start", lambda: cli.run("session", "start"))
        # A CI emulator sometimes raises "<app> isn't responding" (Close app / Wait) over
        # the app; the Pixel Launcher did on CI. This rule presses Wait wherever
        # an action or a wait meets that dialog, and carries on. No test is retried.
        # "responding" alone, because newer Android writes "isn’t" with a typographic
        # apostrophe. The .NET suite declares the same rule (DeviceSession.cs).
        cli.run("dialogs", "--clear")
        cli.run("dialogs", "--when", "responding", "--press", "Wait")
    try:
        yield cli
        rep = getattr(request.node, "rep_call", None)
        if rep is not None and rep.failed:
            shot = request.node.path.parent / f".failure-{request.node.name}.png"
            try:
                # The raw hierarchy shows every window, including one Mobium may read as a dialog.
                allure.attach(cli.run("source").get("source", ""), name="raw hierarchy on failure",
                              attachment_type=allure.attachment_type.XML)
                cli.run("screenshot", "-o", str(shot))
                allure.attach.file(str(shot), name="screenshot on failure", attachment_type=allure.attachment_type.PNG)
            except Exception as exc:
                allure.attach(repr(exc), name="screenshot unavailable", attachment_type=allure.attachment_type.TEXT)
            finally:
                shot.unlink(missing_ok=True)
    finally:
        with allure.step("Quit the test's Mobium session"):
            cli.run("session", "end")
            status = cli.run("session", "status")
            assert status.get("sessions") == [], f"a session is still open: {status}"


@pytest.fixture
def catalog(mobium):
    """Morpho Market's catalog, launched with its data cleared."""
    return CatalogScreen(mobium).launch_fresh()


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, "rep_" + rep.when, rep)
