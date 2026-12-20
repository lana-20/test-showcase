#!/usr/bin/env python3
"""Runs a suite on a booted emulator, and records what the emulator and adb did.

    python3 ci/android/run_suite.py mobium bash ci/run-mobium.sh

The suite reaches the emulator over TCP (adb_tcp.py says why), through
ANDROID_SERIAL. android-emulator-runner presets that to the emulator's own
link, so an emulator-NNNN there is switched too. Any other device, such as a
phone, is used as it is.

If the device drops, or the suite fails, out/device-logs/<name>/ keeps:

    events.log    every adb state change, with the busiest processes at each drop
    host.log      load, free memory and CPU and disk stalls, every 5 seconds
    logcat.txt    the device's own log, including adbd
    adb-server.log  what the adb server wrote meanwhile

A clean run keeps nothing. The exit code is the suite's own, and no test is
retried. Times are UTC, except in logcat.txt: the device's clock.

The device log is the file the emulator writes itself (its -logcat-output
option), named by EMULATOR_LOG. Streaming it over adb can break the link it is
there to watch. Without EMULATOR_LOG it is read once, after the suite.
"""
import datetime as dt
import os
import pathlib
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time

import adb_tcp

REPO = pathlib.Path(__file__).resolve().parents[2]
EMULATOR = "emulator-5554"
ADB_PORT = int(os.environ.get("ANDROID_ADB_SERVER_PORT", "5037"))


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def output(*cmd: str) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"{cmd[0]}: {e}\n"


class DeviceLog:
    def __init__(self, folder: pathlib.Path, serial: str):
        self.folder = folder
        self.serial = serial       # the one the suite uses: only its drops count
        self.states = {}           # every serial's adb state, as last reported
        self.dropped_at = None     # time.monotonic() at the start of a drop
        self.drops = 0
        self.stop = threading.Event()
        self.events = open(folder / "events.log", "w", encoding="utf-8", buffering=1)
        self.threads = [threading.Thread(target=t, daemon=True) for t in (self.track, self.host)]

    def event(self, text: str) -> None:
        self.events.write(f"{now()}  {text}\n")

    # ---- adb's view: the server pushes each state change, so nothing is polled
    def track(self) -> None:
        while not self.stop.is_set():
            try:
                with socket.create_connection(("127.0.0.1", ADB_PORT), timeout=5) as s:
                    request = b"host:track-devices"
                    s.sendall(b"%04x%s" % (len(request), request))
                    s.settimeout(None)
                    stream = s.makefile("rb")
                    if stream.read(4) != b"OKAY":
                        raise OSError("adb refused track-devices")
                    while size := stream.read(4):
                        rows = stream.read(int(size, 16)).decode(errors="replace").splitlines()
                        states = dict(r.split("\t", 1) for r in rows if "\t" in r)
                        for serial in {self.serial, *states, *self.states}:
                            self.changed(serial, states.get(serial, "missing"))
                self.gone("closed the connection")
            except (OSError, ValueError) as e:
                self.gone(str(e) or "closed the connection")
            self.stop.wait(0.5)

    def gone(self, why: str) -> None:
        if self.states.get(self.serial) != "adb server gone":
            self.event(f"adb server: {why}")
        for serial in {self.serial, *self.states}:
            self.changed(serial, "adb server gone")

    def changed(self, serial: str, state: str) -> None:
        was = self.states.get(serial)
        if state == was or self.stop.is_set():
            return
        self.states[serial] = state
        self.event(f"{serial}: {was or 'start'} -> {state}")
        if serial != self.serial:
            return
        if state == "device" and self.dropped_at is not None:
            self.event(f"back after {time.monotonic() - self.dropped_at:.1f} s")
            self.dropped_at = None
        elif was == "device":
            self.drops += 1
            self.dropped_at = time.monotonic()
            threading.Thread(target=self.processes, daemon=True).start()

    def processes(self) -> None:
        if sys.platform == "linux":
            # ps averages over a process's life there; top's second pass covers the last half second.
            top = output("top", "-b", "-n", "2", "-d", "0.5", "-w", "160")
            rows = top[top.rfind("top - "):].splitlines()[:25]
        else:
            rows = output("ps", "-Aro", "pid,%cpu,%mem,etime,comm").splitlines()[:16]
        self.event("busiest processes\n" + "\n".join("    " + r for r in rows))

    # ---- the machine: was it out of CPU, memory or disk when the device dropped?
    def host(self) -> None:
        with open(self.folder / "host.log", "w", encoding="utf-8", buffering=1) as out:
            while True:
                load = " ".join(f"{x:.2f}" for x in os.getloadavg())
                line = f"{now()}  load {load} of {os.cpu_count()} CPUs"
                try:
                    free = re.search(r"MemAvailable:\s+(\d+)", pathlib.Path("/proc/meminfo").read_text())
                    line += f"  free {int(free[1]) // 1024} MB"
                    for what in ("cpu", "io", "memory"):
                        some = pathlib.Path(f"/proc/pressure/{what}").read_text().split()[1]
                        line += f"  {what} stall {some.split('=')[1]}%"
                except (OSError, TypeError, IndexError):
                    pass    # not Linux, or a kernel without pressure counters
                out.write(line + "\n")
                if self.stop.wait(5):
                    return

    def finish(self) -> None:
        self.stop.set()
        self.threads[1].join(timeout=5)    # the tracker may be blocked on adb: it dies with us

    # ---- the device's own log, only once the suite is over
    def save_logcat(self) -> None:
        written = os.environ.get("EMULATOR_LOG")
        if written and os.path.exists(written):
            shutil.copyfile(written, self.folder / "logcat.txt")
        else:
            with open(self.folder / "logcat.txt", "wb") as out:
                try:
                    subprocess.run(["adb", "-s", self.serial, "logcat", "-d", "-b", "main,system,crash"],
                                   stdout=out, stderr=subprocess.STDOUT, timeout=60)
                except subprocess.TimeoutExpired:
                    out.write(b"adb logcat did not finish in 60 s\n")


def adb_server_log() -> pathlib.Path:
    return pathlib.Path(os.environ.get("ANDROID_ADB_LOG_PATH")
                        or pathlib.Path(tempfile.gettempdir()) / f"adb.{os.getuid()}.log")


def main() -> int:
    if len(sys.argv) < 3:
        sys.exit("usage: run_suite.py <name> <command> [args]")
    name, command = sys.argv[1], sys.argv[2:]
    # The report job merges every suite's out/ into one folder, so each needs its own name.
    runner = os.environ.get("RUNNERS")  # Mobium .NET runs one job per test runner
    name += f"-{runner}" if runner else ""
    folder = pathlib.Path(os.environ.get("OUT_DIR", REPO / "out")) / "device-logs" / name
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)

    serial = os.environ.get("ANDROID_SERIAL") or EMULATOR
    if serial.startswith("emulator-"):
        serial = adb_tcp.connect(serial)
    os.environ["ANDROID_SERIAL"] = serial    # for the suite, and for every adb it calls
    log = DeviceLog(folder, serial)
    server_log = adb_server_log()
    start = server_log.stat().st_size if server_log.exists() else 0
    for t in log.threads:
        t.start()

    suite = subprocess.Popen(command)
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda s, _: suite.send_signal(s))
    code = suite.wait()
    code = 128 - code if code < 0 else code    # killed by a signal: report it as a shell does

    log.event(f"suite ended with exit code {code}")
    log.finish()
    times = {0: "0 times", 1: "once"}.get(log.drops, f"{log.drops} times")
    print(f"{serial} dropped off adb {times} during {name}", flush=True)
    if code == 0 and not log.drops:
        shutil.rmtree(folder)
        return code
    if server_log.exists():
        with open(server_log, "rb") as f:
            f.seek(start if server_log.stat().st_size >= start else 0)
            (folder / "adb-server.log").write_bytes(f.read())
    log.save_logcat()
    if log.drops:
        print(f"::warning::{serial} dropped off adb {times} during {name}: see device-logs/{name} in the results artifact")
    print(f"Device logs kept in {folder}")
    print((folder / "events.log").read_text(encoding="utf-8"), flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
