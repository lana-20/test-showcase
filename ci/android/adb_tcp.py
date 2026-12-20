"""Reaches the emulator's adbd over TCP instead of the emulator's own adb link.

That link, the one adb lists as emulator-5554, breaks now and then under load:
adbd logs "connection terminated: write failed", the adb server "read failed",
and every adb command and port forward in use dies, with both ends still
running. adbd also listens on TCP port 5555 inside the device, so a port
redirect reaches it without that link.

If TCP is not up in time, the suite uses the emulator's link, with a warning.
"""
import re
import subprocess
import time

HOST_PORT = 5600    # outside 5555-5585, which adb scans for emulators
BUDGET_S = 60
REDIAL_S = 12       # a first connect can stay offline for good, and only a new one helps


def _adb(*args: str, timeout: float = 15) -> str:
    try:
        r = subprocess.run(["adb", *args], capture_output=True, text=True, errors="replace", timeout=timeout)
        return (r.stdout + r.stderr).strip()
    except subprocess.TimeoutExpired:
        return f"adb {args[0]} did not finish in {timeout:.0f} s"


def _boot_id(serial: str) -> str:
    """Differs between devices and between boots: proof that two serials are one device."""
    out = _adb("-s", serial, "shell", "cat", "/proc/sys/kernel/random/boot_id")
    return out if re.fullmatch(r"[0-9a-f-]{36}", out) else ""


def connect(emulator: str, host_port: int = HOST_PORT, budget_s: float = BUDGET_S) -> str:
    """The serial to use: the TCP one, or the emulator's own if TCP is not up in time."""
    serial = f"127.0.0.1:{host_port}"
    start = time.monotonic()
    wanted = _boot_id(emulator)
    said = _adb("-s", emulator, "emu", "redir", "add", f"tcp:{host_port}:5555")
    # A redirect left by an earlier run will do: the boot id shows where it leads.
    if wanted and ("KO" not in said or "already active" in said):
        while time.monotonic() - start < budget_s:
            dialed = time.monotonic()
            said = _adb("connect", serial)
            while time.monotonic() - dialed < REDIAL_S:
                state = _adb("-s", serial, "get-state")
                if state == "device":
                    if _boot_id(serial) == wanted:
                        print(f"adb reaches {emulator} over TCP, as {serial}, after {time.monotonic() - start:.1f} s", flush=True)
                        return serial
                    state = "another device"
                said = f"{said}; {state}"
                time.sleep(0.5)
            _adb("disconnect", serial)
    _adb("disconnect", serial)    # so that nothing can pick it up half-connected
    print(f"::warning::adb over TCP was not up after {time.monotonic() - start:.0f} s, so the suite uses {emulator}: "
          f"{said[-300:] or 'the device gave no boot id'}", flush=True)
    return emulator
