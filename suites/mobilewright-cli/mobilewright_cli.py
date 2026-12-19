"""The `mobilewright-cli` command line, run by the tests the way a person or a
coding agent types it, with no model involved. Every command is an Allure step
with the command line and its JSON output attached. A failed command raises
CliError with the exit code and the message mobilewright-cli printed."""

from __future__ import annotations

import json
import os
import pathlib
import subprocess

import allure

CLI = pathlib.Path(__file__).resolve().parent / "node_modules" / ".bin" / "mobilewright-cli"
SERIAL = os.environ.get("ANDROID_SERIAL", "emulator-5554")
PACKAGE = "dev.mobium.shop"


def adb(*args: str) -> str:
    """adb for what mobilewright-cli leaves to the platform: naming the AVD and
    clearing an app's data."""
    return subprocess.run(["adb", "-s", SERIAL, *args], check=True, capture_output=True, text=True, timeout=60).stdout


def device_name() -> str:
    """mobilewright-cli names an emulator by its AVD, not by its adb serial."""
    return os.environ.get("DEVICE_NAME") or adb("emu", "avd", "name").splitlines()[0].strip()


class CliError(AssertionError):
    def __init__(self, args: list[str], exit_code: int, message: str):
        self.exit_code = exit_code
        self.message = message
        super().__init__(f"mobilewright-cli {' '.join(args)} exited {exit_code}: {message}")


class MobilewrightCli:
    """One named session on one device. The session keeps its refs between
    commands, and its snapshots in `folder`, the test's own."""

    def __init__(self, session: str, device: str, folder: pathlib.Path):
        self.options = ["-s", session, "--device", device, "--json"]
        self.folder = folder

    def run(self, *args: str) -> dict | list:
        cmd = [str(CLI), *self.options, *args]
        with allure.step(f"mobilewright-cli {' '.join(args)}"):
            done = subprocess.run(cmd, cwd=self.folder, capture_output=True, text=True, timeout=120)
            allure.attach(" ".join(["mobilewright-cli", *cmd[1:]]), name="command",
                          attachment_type=allure.attachment_type.TEXT)
            output = done.stdout.strip() or done.stderr.strip()
            allure.attach(output or "(no output)", name="output", attachment_type=allure.attachment_type.JSON)
            try:
                payload = json.loads(output) if output else {}
            except ValueError:
                payload = {"text": output}
            if done.returncode != 0:
                message = payload.get("error") or output if isinstance(payload, dict) else output
                raise CliError(list(args), done.returncode, str(message))
            return payload
