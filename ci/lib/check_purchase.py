"""Every suite must make the same purchase. Compares the top-level Allure
steps of the test tagged purchase-e2e with suites/common/purchase.json:
the same names, in the same order, none missing and none added. A failed
purchase stops early, so its steps need only be the start of the list. The
steps a framework or a session adds around the purchase (SESSION) are left out:
each suite starts and quits its session its own way.

  python3 ci/lib/check_purchase.py [--shard] <allure-results-dir>...

With --shard, results without the purchase are fine: another shard ran it.
"""

import json
import pathlib
import re
import sys

SPEC = json.loads((pathlib.Path(__file__).resolve().parents[2] / "suites/common/purchase.json").read_text())

SESSION = re.compile(r"Start the test's |Quit the test's |Wait for .* to be online and booted$"
                     r"|Start a \w+ session with WebDriver BiDi |Answer an \"isn't responding\" dialog|The device (was|dropped) "
                     r"|Capture the screen on failure$|(Before|After) Hooks$|Worker Cleanup$")


def purchases(results: pathlib.Path) -> list[dict]:
    found = [json.loads(p.read_text()) for p in sorted(results.glob("*-result.json"))]
    return [r for r in found if any(l["name"] == "tag" and l["value"] == SPEC["tag"] for l in r.get("labels", []))]


def problems(results: pathlib.Path, shard: bool) -> list[str]:
    runs = purchases(results)
    if not runs:
        return [] if shard else [f"{results}: no test is tagged {SPEC['tag']}"]
    found = []
    for run in runs:
        steps = [s["name"] for s in run.get("steps", []) if not SESSION.match(s["name"])]
        want = SPEC["steps"]
        if run.get("status") != "passed":
            want = want[:len(steps)]
        if steps != want:
            at = next((i for i, (a, b) in enumerate(zip(steps, want)) if a != b), min(len(steps), len(want)))
            got = steps[at] if at < len(steps) else "nothing"
            expected = want[at] if at < len(want) else "nothing"
            found.append(f"{run['name']}: step {at + 1} is {got!r}, purchase.json says {expected!r}")
    return found


if __name__ == "__main__":
    dirs = [pathlib.Path(a) for a in sys.argv[1:] if a != "--shard"]
    if not dirs:
        sys.exit(__doc__)
    found = [p for d in dirs for p in problems(d, "--shard" in sys.argv)]
    print("\n".join(found) or (f"The purchase has the {len(SPEC['steps'])} shared steps, in order" if any(map(purchases, dirs))
                              else "The purchase ran in another shard"))
    sys.exit(bool(found))
