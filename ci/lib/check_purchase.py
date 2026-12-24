"""Every suite must make the same purchase, and nothing else, so the suites can
be compared. This reads a run's Allure results and fails it unless they hold
exactly one test: the purchase in suites/common/purchase.json, with its name and
its tag, and with its steps as the top-level Allure steps: the same names, in the
same order, none missing and none added. A failed test stops early, so its steps
need only be the start of the list. The steps a framework or a session adds
around the test (SESSION) are left out: each suite starts and quits its session
its own way.

  python3 ci/lib/check_purchase.py <allure-results-dir>
"""

import argparse
import json
import pathlib
import re
import sys

COMMON = pathlib.Path(__file__).resolve().parents[2] / "suites/common"
PURCHASE = json.loads((COMMON / "purchase.json").read_text(encoding="utf-8"))

SESSION = re.compile(r"Start the test's |Quit the test's |Wait for .* to be online and booted$"
                     r"|Start a \w+ session with WebDriver BiDi |Answer an \"isn't responding\" dialog|The device (was|dropped) "
                     r"|Capture the screen on failure$|(Before|After) Hooks$|Worker Cleanup$")


def is_attachment(step: dict) -> bool:
    """allure-playwright reports an attachment, such as a failure's screenshot, as a step of its own."""
    return step["name"] in {a["name"] for a in step.get("attachments", [])}


def problem(run: dict) -> "str | None":
    """How this test differs from the purchase, if it does."""
    if run["name"] != PURCHASE["test"]:
        return f"{run['name']!r} is not the purchase, {PURCHASE['test']!r}"
    return difference(run, PURCHASE["tag"], PURCHASE["steps"])


def difference(run: dict, tag: str, shared: list[str]) -> "str | None":
    """How this test's tag or steps differ from the shared ones, if they do."""
    if tag not in {l["value"] for l in run.get("labels", []) if l["name"] == "tag"}:
        return f"the test is not tagged {tag}"
    steps = [s["name"] for s in run.get("steps", []) if not SESSION.match(s["name"]) and not is_attachment(s)]
    want = shared if run.get("status") == "passed" else shared[:len(steps)]
    if steps == want:
        return None
    at = next((i for i, (a, b) in enumerate(zip(steps, want)) if a != b), min(len(steps), len(want)))
    got = repr(steps[at]) if at < len(steps) else "missing"
    expected = repr(want[at]) if at < len(want) else "nothing more"
    return f"step {at + 1} is {got}, the shared test says {expected}"


def check(results: pathlib.Path) -> list[str]:
    """The problems found; none when the run is the purchase and nothing else."""
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(results.glob("*-result.json"))]
    found = [p for r in runs if (p := problem(r))]
    if len(runs) != 1:
        found.append(f"{len(runs)} tests ran; a suite runs one, the purchase")
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", type=pathlib.Path)
    found = check(ap.parse_args().results)
    print("\n".join(f"[purchase] {line}" for line in (found or [f"one test, with no step that differs from the {len(PURCHASE['steps'])} shared steps"])))
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
