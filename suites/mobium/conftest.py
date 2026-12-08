"""Fixtures. Every test is atomic: it starts its own Mobium session, finds
MobiumApp freshly launched, and quits its session when it ends.

The tests take turns, because one emulator runs one app in front: they are
independent, but not run at the same time. MobiumApp is installed once per run,
from a short session of its own."""

from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys

import allure
import pytest
from mobium import start

# Waits for the emulator, and retries a session setup the device dropped (android_device.py).
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "android-common"))
import android_device  # noqa: E402

from screens.mobiumapp import PACKAGE, DialogScreen, FeedScreen, FormScreen, HomeScreen, LoginScreen

APK = pathlib.Path(os.environ.get("APP_PATH", "apps/MobiumApp-android.apk")).resolve()


def adb(*args: str) -> str:
    """adb for the two things Mobium leaves to the platform here: opening an
    activity by name, and reading the package list in a sanity check."""
    cmd = [shutil.which("adb") or "adb"]
    if os.environ.get("ANDROID_SERIAL"):
        cmd += ["-s", os.environ["ANDROID_SERIAL"]]
    return subprocess.run(cmd + list(args), check=True, capture_output=True, text=True, timeout=60).stdout


class StepDevice:
    """Wraps a Mobium Device so every call shows up as an Allure step."""

    def __init__(self, device):
        self._device = device

    def __getattr__(self, name):
        attr = getattr(self._device, name)
        if not callable(attr):
            return attr

        def stepped(*args, **kwargs):
            shown = ", ".join([repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()])
            with allure.step(f"mobium {name}({shown})"):
                return attr(*args, **kwargs)

        return stepped


def _start_session():
    """Waits for the device, then starts a session: once more only if the device
    dropped while it started."""
    android_device.wait_until_ready()
    return android_device.setup("the Mobium session start", _open_session)


def _open_session():
    d = start(platform="android", device=os.environ.get("ANDROID_SERIAL"), call_timeout=300)
    # A CI emulator sometimes raises "<app> isn't responding" (Close app / Wait) over
    # the app; the Pixel Launcher did on CI. This rule presses Wait wherever
    # an action or a wait meets that dialog, and carries on. No test is retried.
    # "responding" alone, because newer Android writes "isn’t" with a typographic
    # apostrophe. The .NET suite declares the same rule (DeviceSession.cs).
    d.clear_dialog_rules()
    d.add_dialog_rule("responding", "Wait")
    return d


@pytest.fixture(scope="session")
def installed_apk():
    """Install MobiumApp once per run, then quit that session."""
    assert APK.exists(), f"MobiumApp APK not found at {APK}; set APP_PATH"
    with allure.step(f"Prepare the device: install {APK.name}"):
        d = _start_session()
        try:
            d.install(str(APK))
        finally:
            d.quit()
    return APK


@pytest.fixture
def device(installed_apk, request):
    """This test's own Mobium session: started before the test, quit after it."""
    with allure.step("Start the test's Mobium session on Android"):
        d = _start_session()
    try:
        yield StepDevice(d)
        rep = getattr(request.node, "rep_call", None)
        if rep is not None and rep.failed:
            try:
                allure.attach(d.screenshot(), name="screenshot on failure",
                              attachment_type=allure.attachment_type.PNG)
                allure.attach("\n".join(str(e) for e in d.map()), name="map on failure",
                              attachment_type=allure.attachment_type.TEXT)
                # The raw hierarchy shows every window, including one Mobium may read as a dialog.
                allure.attach(str(d.source()), name="raw hierarchy on failure",
                              attachment_type=allure.attachment_type.XML)
            except Exception as exc:
                allure.attach(repr(exc), name="screenshot unavailable", attachment_type=allure.attachment_type.TEXT)
    finally:
        with allure.step("Quit the test's Mobium session"):
            d.quit()


@pytest.fixture
def home(device):
    """MobiumApp, launched fresh for this test, on its home screen."""
    with allure.step("Launch MobiumApp fresh"):
        device.terminate(PACKAGE)
        device.launch(PACKAGE)
    return HomeScreen(device).wait_shown()


def _open(home, key, screen):
    home.open(key)
    return screen(home.device).wait_shown()


@pytest.fixture
def login(home):
    return _open(home, "login", LoginScreen)


@pytest.fixture
def form(home):
    return _open(home, "form", FormScreen)


@pytest.fixture
def dialogs(home):
    return _open(home, "dialogs", DialogScreen)


@pytest.fixture
def feed(home):
    return _open(home, "feed", FeedScreen)


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, "rep_" + rep.when, rep)
