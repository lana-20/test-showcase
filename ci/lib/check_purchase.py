"""Every mobile suite must make the same purchase. Compares the top-level Allure
steps of the test tagged purchase-e2e with suites/android-common/purchase.json:
the same names, in the same order, none missing and none added. A failed
purchase stops early, so its steps need only be the start of the list.

  python3 ci/lib/check_purchase.py <allure-results-dir>...
"""

import json
import pathlib
import sys

SPEC = json.loads((pathlib.Path(__file__).resolve().parents[2] / "suites/android-common/purchase.json").read_text())


def problems(results: pathlib.Path) -> list[str]:
    runs = []
    for path in sorted(results.glob("*-result.json")):
        result = json.loads(path.read_text())
        if any(l["name"] == "tag" and l["value"] == SPEC["tag"] for l in result.get("labels", [])):
            runs.append(result)
    if not runs:
        return [f"{results}: no test is tagged {SPEC['tag']}"]
    found = []
    for run in runs:
        steps, want = [s["name"] for s in run.get("steps", [])], SPEC["steps"]
        if run["status"] != "passed":
            want = want[:len(steps)]
        if steps != want:
            at = next((i for i, (a, b) in enumerate(zip(steps, want)) if a != b), min(len(steps), len(want)))
            got = steps[at] if at < len(steps) else "nothing"
            expected = want[at] if at < len(want) else "nothing"
            found.append(f"{run['name']}: step {at + 1} is {got!r}, purchase.json says {expected!r}")
    return found


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    found = [p for d in sys.argv[1:] for p in problems(pathlib.Path(d))]
    print("\n".join(found) or f"The purchase has the {len(SPEC['steps'])} shared steps, in order")
    sys.exit(bool(found))
