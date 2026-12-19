"""The emulator's health, as adb reports it, for the Android suites' session
setup (suites/appium-mcp, mobium*, mobilewright-*; the Java and .NET
suites have the same rule in DeviceReadiness.java and Adb.cs).

A CI emulator can drop offline for a moment. Before a session, the suites wait
until it is online and booted. If session setup still fails and adb then shows
the device offline or missing, setup is tried once more after the device is
back. That second try is its own Allure step, with the first error attached.
A setup failure on a healthy device is raised as it is, and a test's body is
never retried."""

from __future__ import annotations

import contextlib
import os
import shutil
import subprocess
import time
from typing import Awaitable, Callable, TypeVar

import allure

SERIAL = os.environ.get("ANDROID_SERIAL", "emulator-5554")
T = TypeVar("T")


def _adb(*args: str, timeout: int = 30) -> subprocess.CompletedProcess:
    return subprocess.run([shutil.which("adb") or "adb", "-s", SERIAL, *args],
                          capture_output=True, text=True, timeout=timeout)


def state() -> str:
    """"ready", or what is wrong: "offline", "missing", "booting"."""
    try:
        got = _adb("get-state")
    except subprocess.TimeoutExpired:
        return "offline"
    if got.returncode != 0:
        return "offline" if "offline" in got.stderr else "missing"
    if got.stdout.strip() != "device":
        return got.stdout.strip() or "missing"
    boot = _adb("shell", "getprop", "sys.boot_completed")
    return "ready" if boot.stdout.strip() == "1" else "booting"


def wait_until_ready(timeout_s: int = 120) -> None:
    """A precondition before a session: the device is online and booted."""
    with allure.step(f"Wait for {SERIAL} to be online and booted"):
        deadline = time.monotonic() + timeout_s
        while (now := state()) != "ready":
            assert time.monotonic() < deadline, f"{SERIAL} not ready after {timeout_s} s: {now}"
            time.sleep(0.5)


def wait_until_keyboard_gone(timeout_s: int = 10) -> None:
    """After something closes it. The keyboard takes about half a second to slide
    away, and until then a tap on what it covered lands on a key instead."""
    with allure.step("Wait for the keyboard to slide away"):
        deadline = time.monotonic() + timeout_s
        while "isOnScreen=true" in _adb("shell", "dumpsys", "window", "InputMethod").stdout:
            assert time.monotonic() < deadline, f"the keyboard is still on screen after {timeout_s} s"
            time.sleep(0.05)


@contextlib.contextmanager
def _second_try_step(what: str, now: str, first: BaseException):
    with allure.step(f"The device was {now} when {what} failed: wait for it, then try once more"):
        allure.attach(f"{type(first).__name__}: {first}", name="first error", attachment_type=allure.attachment_type.TEXT)
        yield


def setup(what: str, start: Callable[[], T]) -> T:
    """Runs one session setup; tries it once more only if the device dropped."""
    try:
        return start()
    except Exception as first:
        now = state()
        if now == "ready":
            raise
        with _second_try_step(what, now, first):
            wait_until_ready()
            return start()


async def asetup(what: str, start: Callable[[], Awaitable[T]]) -> T:
    """setup() for an async session start (the MCP suites)."""
    try:
        return await start()
    except Exception as first:
        now = state()
        if now == "ready":
            raise
        with _second_try_step(what, now, first):
            wait_until_ready()
            return await start()
