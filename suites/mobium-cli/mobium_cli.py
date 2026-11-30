"""The `mobium` command line, run by the tests the way a person or a coding
agent types it, with no model involved. Every command is an Allure step with
the command line and its JSON output attached. A failed command raises
CliError with Mobium's exit code and its error code (no_such_element, ...)."""

from __future__ import annotations

import json
import os
import subprocess

import allure

MOBIUM = os.environ.get("MOBIUM_BIN", "mobium")
SERIAL = os.environ.get("ANDROID_SERIAL", "emulator-5554")


class CliError(AssertionError):
    def __init__(self, args: list[str], exit_code: int, payload: dict):
        self.exit_code = exit_code
        self.code = payload.get("code")
        self.message = payload.get("message") or payload.get("error") or str(payload)
        super().__init__(f"mobium {' '.join(args)} exited {exit_code} ({self.code}): {self.message}")


class Mobium:
    """One device's command line. Every command names the emulator with --device."""

    def __init__(self, serial: str = SERIAL):
        self.serial = serial

    def run(self, *args: str) -> dict:
        cmd = [MOBIUM, "--json", "--device", self.serial, *args]
        with allure.step(f"mobium {' '.join(args)}"):
            done = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            allure.attach(" ".join(cmd), name="command", attachment_type=allure.attachment_type.TEXT)
            allure.attach(done.stdout or "(no output)", name="output", attachment_type=allure.attachment_type.JSON)
            if done.stderr.strip():
                allure.attach(done.stderr, name="stderr", attachment_type=allure.attachment_type.TEXT)
            try:
                payload = json.loads(done.stdout) if done.stdout.strip() else {}
            except ValueError:
                payload = {"text": done.stdout}
            if done.returncode != 0:
                raise CliError(list(args), done.returncode, payload)
            return payload
