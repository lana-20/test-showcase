"""Every API suite must run the same tests, so the suites can be compared. This
reads a run's Allure results and fails it unless the names of its tests are
exactly those in suites/common/api-cases.json, each run once.

  python3 ci/lib/check_api.py <allure-results-dir>
"""

import collections
import json
import pathlib
import sys

CASES = pathlib.Path(__file__).resolve().parents[2] / "suites/common/api-cases.json"


def main() -> int:
    want = collections.Counter(json.loads(CASES.read_text(encoding="utf-8"))["tests"])
    results = pathlib.Path(sys.argv[1]).glob("*-result.json")
    got = collections.Counter(json.loads(p.read_text(encoding="utf-8"))["name"] for p in results)
    for name in (want - got).elements():
        print(f"[api] not run: {name}")
    for name in (got - want).elements():
        print(f"[api] not one of the shared tests, or run twice: {name}")
    if got == want:
        print(f"[api] the {want.total()} shared tests, each run once")
    return got != want


if __name__ == "__main__":
    sys.exit(main())
