"""Reaches the emulator's adbd over TCP instead of the emulator's own adb link.

That link, the one adb lists as emulator-5554, breaks now and then under load:
adbd logs "connection terminated: write failed", the adb server "read failed",
and every adb command and port forward in use dies, with both ends still
running. adbd also listens on TCP port 5555 inside the device, so a port
redirect reaches it without that link.

The redirect leads to 10.0.2.15, the device's simulated mobile network, which
comes up about 30 seconds after a CI emulator has booted. A dial before that
hangs, even once the network is there, so its route is waited for first. On
some boots Wi-Fi gets there first, nothing asks for mobile data any more, and it
never comes up. Airplane mode on and off makes Android ask again.

If TCP is not up in time, the suite uses the emulator's link, with a warning.
"""
import re
import subprocess
import time

HOST_PORT = 5600    # outside 5555-5585, which adb scans for emulators
ROUTE = re.compile(r"default via \S+ dev eth0")    # the address alone is listed while the network is down
NETWORK_S = 40      # for the mobile network to come up, and as long again after airplane mode
BUDGET_S = 45      # to connect, once the network is up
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


def _wait_for_network(emulator: str) -> bool:
    deadline = time.monotonic() + NETWORK_S
    while time.monotonic() < deadline:
        if ROUTE.search(_adb("-s", emulator, "shell", "ip", "-4", "route", "show", "table", "all")):
            return True
        time.sleep(0.5)
    return False


def _network_up(emulator: str) -> bool:
    if _wait_for_network(emulator):
        return True
    print(f"{emulator} has no mobile network after {NETWORK_S} s: turning airplane mode on and off", flush=True)
    _adb("-s", emulator, "shell", "cmd", "connectivity", "airplane-mode", "enable")
    time.sleep(2)
    _adb("-s", emulator, "shell", "cmd", "connectivity", "airplane-mode", "disable")
    return _wait_for_network(emulator)


def connect(emulator: str, host_port: int = HOST_PORT, budget_s: float = BUDGET_S) -> str:
    """The serial to use: the TCP one, or the emulator's own if TCP is not up in time."""
    serial = f"127.0.0.1:{host_port}"
    begun = time.monotonic()
    network = _network_up(emulator)
    start = time.monotonic()
    wanted = _boot_id(emulator)
    said = _adb("-s", emulator, "emu", "redir", "add", f"tcp:{host_port}:5555")
    # A redirect left by an earlier run will do: the boot id shows where it leads.
    if network and wanted and ("KO" not in said or "already active" in said):
        while time.monotonic() - start < budget_s:
            dialed = time.monotonic()
            said = _adb("connect", serial)
            while time.monotonic() - dialed < REDIAL_S:
                state = _adb("-s", serial, "get-state")
                if state == "device":
                    if _boot_id(serial) == wanted:
                        print(f"adb reaches {emulator} over TCP, as {serial}, after {time.monotonic() - begun:.1f} s "
                              f"({start - begun:.1f} s for its network)", flush=True)
                        return serial
                    state = "another device"
                said = f"{said}; {state}"
                time.sleep(0.5)
            _adb("disconnect", serial)
    _adb("disconnect", serial)    # so that nothing can pick it up half-connected
    print(f"::warning::adb over TCP was not up after {time.monotonic() - begun:.0f} s, so the suite uses {emulator}: "
          f"{said[-300:] if network and wanted else 'the device gave no boot id' if network else 'the device has no mobile network'}", flush=True)
    return emulator
