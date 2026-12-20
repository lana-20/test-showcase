"""Every suite must make the same purchase (suites/common/purchase.json), and
the suites must run the same shorter tests (suites/common/store.json): one set
on the web, one on Android, with the tests both can run in both.
Finds each shared test by its tag and compares its top-level Allure steps with
the file: the same names, in the same order, none missing and none added. A
failed test stops early, so its steps need only be the start of the list. The
steps a framework or a session adds around a test (SESSION) are left out: each
suite starts and quits its session its own way.

  python3 ci/lib/check_shared_steps.py --suite <suite> [--shard] <allure-results-dir>

--suite is the folder under suites/. With --shard, a shared test may be absent:
another shard ran it, and ci/lib/merge_shards.py checks them all together.
"""

import argparse
import json
import pathlib
import re
import sys

COMMON = pathlib.Path(__file__).resolve().parents[2] / "suites/common"
PURCHASE = json.loads((COMMON / "purchase.json").read_text(encoding="utf-8"))
STORE = json.loads((COMMON / "store.json").read_text(encoding="utf-8"))

SESSION = re.compile(r"Start the test's |Quit the test's |Wait for .* to be online and booted$"
                     r"|Start a \w+ session with WebDriver BiDi |Answer an \"isn't responding\" dialog|The device (was|dropped) "
                     r"|Capture the screen on failure$|(Before|After) Hooks$|Worker Cleanup$")


def shared_tests(suite: str) -> list[dict]:
    """The shared tests a suite must run, each with its test name, tag and steps."""
    places = {place for place, suites in STORE["suites"].items() if suite in suites}
    if not places:
        sys.exit(f"{suite} is not listed under suites in suites/common/store.json")
    return [PURCHASE, *(t for t in STORE["tests"].values() if places & set(t["on"]))]


def tags(result: dict) -> set[str]:
    return {l["value"] for l in result.get("labels", []) if l["name"] == "tag"}


def problem(run: dict, spec: dict) -> "str | None":
    if not run["name"].endswith(spec["test"]):    # a suite may put its tool's name in front
        return f"tagged {spec['tag']}, but it is not named {spec['test']!r}"
    steps = [s["name"] for s in run.get("steps", []) if not SESSION.match(s["name"])]
    want = spec["steps"] if run.get("status") == "passed" else spec["steps"][:len(steps)]
    if steps == want:
        return None
    at = next((i for i, (a, b) in enumerate(zip(steps, want)) if a != b), min(len(steps), len(want)))
    got = repr(steps[at]) if at < len(steps) else "missing"
    expected = repr(want[at]) if at < len(want) else "nothing more"
    return f"step {at + 1} is {got}, the shared steps say {expected}"


def check(suite: str, results: pathlib.Path, shard: bool = False) -> "tuple[list[str], list[str]]":
    """The problems found, and a line on each shared test that ran."""
    found, ran = [], []
    everything = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(results.glob("*-result.json"))]
    for spec in shared_tests(suite):
        runs = [r for r in everything if spec["tag"] in tags(r)]
        if not runs and not shard:
            found.append(f"no test is tagged {spec['tag']} ({spec['test']})")
        found += [f"{r['name']}: {p}" for r in runs if (p := problem(r, spec))]
        passed = sum(r.get("status") == "passed" for r in runs)
        if passed:
            ran.append(f"{spec['test']}: the {len(spec['steps'])} shared steps, in order")
        if len(runs) > passed:
            ran.append(f"{spec['test']}: did not pass, so its later steps were not compared")
    return found, ran


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--suite", required=True)
    ap.add_argument("--shard", action="store_true")
    ap.add_argument("results", type=pathlib.Path)
    args = ap.parse_args()
    found, ran = check(args.suite, args.results, args.shard)
    print("\n".join(f"[shared steps] {line}" for line in (found or ran or ["all of them ran in other shards"])))
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
