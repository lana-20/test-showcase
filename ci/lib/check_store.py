"""The store shard of every sharded suite must run the same tests, so the suites
can be compared. This reads a run's Allure results and fails it unless they hold
each test in suites/common/store-cases.json once and nothing else, with its tag
and with its steps as the top-level Allure steps, as check_purchase.py asks of the
purchase.

  python3 ci/lib/check_store.py <allure-results-dir>
"""

import collections
import json
import pathlib
import sys

from check_purchase import COMMON, difference

STORE = json.loads((COMMON / "store-cases.json").read_text(encoding="utf-8"))
CASES = {c["test"]: c["steps"] for c in STORE["tests"].values()}


def check(results: pathlib.Path) -> list[str]:
    """The problems found; none when the run is the shared tests and nothing else."""
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(results.glob("*-result.json"))]
    times = collections.Counter(r["name"] for r in runs)
    found = [f"{name!r} ran {times[name]} times, not once" for name in CASES if times[name] != 1]
    found += [f"{name!r} is not one of the shared tests" for name in times if name not in CASES]
    found += [f"{r['name']!r}: {d}" for r in runs if r["name"] in CASES
              and (d := difference(r, STORE["tag"], CASES[r["name"]]))]
    return found


def main() -> int:
    found = check(pathlib.Path(sys.argv[1]))
    print("\n".join(f"[store] {line}" for line in (found or [f"the {len(CASES)} shared tests, each run once with the shared steps"])))
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
