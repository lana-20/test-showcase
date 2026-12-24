"""Every UI suite must run the same six tests, and nothing else, so the suites can
be compared: the purchase in suites/common/purchase.json and the five around it in
suites/common/store-cases.json. This reads a run's Allure results and fails it
unless they hold each test once, with its name and its tag, and with its steps as
the top-level Allure steps: the same names, in the same order, none missing and none
added. A failed test stops early, so its steps need only be the start of the list.
The steps a framework or a session adds around the test (SESSION) are left out: each
suite starts and quits its session its own way.

The shared steps must themselves read as BDD: Given first, then When, then Then, with
And going on from any of them. A longer test may go round When and Then again.

With --shard, the run is one shard of a sharded suite, and holds only its tests:
purchase or store.

  python3 ci/lib/check_suite.py <allure-results-dir> [--shard purchase|store]
"""

import argparse
import collections
import json
import pathlib
import re
import sys

COMMON = pathlib.Path(__file__).resolve().parents[2] / "suites/common"
PURCHASE = json.loads((COMMON / "purchase.json").read_text(encoding="utf-8"))
STORE = json.loads((COMMON / "store-cases.json").read_text(encoding="utf-8"))

# Each shard's tests: name -> (tag, steps). The two together are the suite.
SHARDS = {
    "purchase": {PURCHASE["test"]: (PURCHASE["tag"], PURCHASE["steps"])},
    "store": {c["test"]: (STORE["tag"], c["steps"]) for c in STORE["tests"].values()},
}

SESSION = re.compile(r"Start the test's |Quit the test's |Wait for .* to be online and booted$"
                     r"|Start a \w+ session with WebDriver BiDi |Answer an \"isn't responding\" dialog|The device (was|dropped) "
                     r"|Capture the screen on failure$|(Before|After) Hooks$|Worker Cleanup$")

BDD = re.compile(r"Given( And)*( When( And)* Then( And)*)+")


def not_bdd(steps: list[str]) -> bool:
    return not BDD.fullmatch(" ".join(s.split(" ", 1)[0] for s in steps))


def is_attachment(step: dict) -> bool:
    """allure-playwright reports an attachment, such as a failure's screenshot, as a step of its own."""
    return step["name"] in {a["name"] for a in step.get("attachments", [])}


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


def check(results: pathlib.Path, cases: dict) -> list[str]:
    """The problems found; none when the run is the shared tests and nothing else."""
    runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(results.glob("*-result.json"))]
    times = collections.Counter(r["name"] for r in runs)
    found = [f"{name!r} does not read Given, When, Then" for name, (_, steps) in cases.items() if not_bdd(steps)]
    found += [f"{name!r} ran {times[name]} times, not once" for name in cases if times[name] != 1]
    found += [f"{name!r} is not one of the shared tests" for name in times if name not in cases]
    found += [f"{r['name']!r}: {d}" for r in runs if r["name"] in cases and (d := difference(r, *cases[r["name"]]))]
    return found


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("results", type=pathlib.Path)
    ap.add_argument("--shard", choices=SHARDS, help="only this shard's tests; without it, all six")
    args = ap.parse_args()
    cases = SHARDS[args.shard] if args.shard else {**SHARDS["purchase"], **SHARDS["store"]}
    found = check(args.results, cases)
    what = "the shared test, run once" if len(cases) == 1 else f"the {len(cases)} shared tests, each run once"
    print("\n".join(f"[tests] {line}" for line in (found or [f"{what}, with the shared Given, When and Then steps"])))
    return bool(found)


if __name__ == "__main__":
    sys.exit(main())
