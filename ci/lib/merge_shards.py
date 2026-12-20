#!/usr/bin/env python3
"""Combine a sharded suite's per-shard status files into one.

Each shard job writes status/<suite>.shard-<i>.json (ci/lib/common.sh) and
its own Allure results, which the report job collects into one directory.
This recounts the suite from those merged results, so the totals are the
report's, and keeps each shard's own counts under "shards". A shard that
wrote no status (its job ended before the tests) makes the suite an error,
never a pass on the shards that did report. A shared test that no shard ran
makes it a failure.

  python3 ci/lib/merge_shards.py --status collected/status \
      --results collected/allure-results [--html playwright=collected/playwright-html]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_shared_steps import check  # noqa: E402
from status import count, judge  # noqa: E402

SHARD_FILE = re.compile(r"^(?P<suite>.+)\.shard-(?P<index>\d+)\.json$")


def combine(suite: str, shards: list[dict], results: pathlib.Path) -> dict:
    shards.sort(key=lambda s: s["shard"]["index"])
    expected = max(s["shard"]["of"] for s in shards)
    totals = count(results / suite)
    exit_code = next((s["exit_code"] for s in shards if s.get("exit_code")), 0)
    outcome, reason = judge(totals, exit_code)
    missing = sorted(set(range(1, expected + 1)) - {s["shard"]["index"] for s in shards})
    if missing:
        outcome = "error"
        reason = (f"Shard {', '.join(f'{i}/{expected}' for i in missing)} reported nothing; "
                  "the results are incomplete.")
    elif outcome == "passed" and (problems := check(suite, results / suite)[0]):
        # Each shard could only check the shared tests it ran.
        outcome, reason = "failed", "The shared steps differ: " + "; ".join(problems)
    first = shards[0]
    merged = {
        "suite": suite,
        "outcome": outcome,
        "exit_code": exit_code,
        "reason": reason,
        **totals,
        "finished_at": max(s["finished_at"] for s in shards),
        "ran_on": first["ran_on"],
        "image": first.get("image"),
        "commit": first.get("commit"),
        "shards": [{
            "index": s["shard"]["index"],
            "of": expected,
            "label": s["shard"].get("label"),
            "outcome": s["outcome"],
            "passed": s["passed"],
            "failed": s["failed"] + s.get("broken", 0),
            "skipped": s["skipped"],
            "total": s["total"],
            "duration_ms": s.get("duration_ms"),
        } for s in shards],
    }
    runners = {}
    for s in shards:
        runners.update(s.get("runners") or {})
    if runners:
        merged["runners"] = runners
    return merged


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", required=True, type=pathlib.Path)
    ap.add_argument("--results", required=True, type=pathlib.Path)
    ap.add_argument("--html", action="append", default=[], help="suite=dir of a merged HTML report")
    args = ap.parse_args()

    groups: dict[str, list[tuple[pathlib.Path, dict]]] = {}
    for f in sorted(args.status.glob("*.shard-*.json")):
        m = SHARD_FILE.match(f.name)
        if m:
            groups.setdefault(m["suite"], []).append((f, json.loads(f.read_text(encoding="utf-8"))))
    html = dict(spec.split("=", 1) for spec in args.html)
    for suite, files in groups.items():
        merged = combine(suite, [s for _, s in files], args.results)
        if suite in html and pathlib.Path(html[suite], "index.html").is_file():
            merged["merged_html"] = f"reports/{suite}-html/"
        (args.status / f"{suite}.json").write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
        for f, _ in files:
            f.unlink()
        parts = ", ".join(f"{s['index']}/{s['of']} {s['passed']} passed" for s in merged["shards"])
        print(f"[shards] {suite}: {merged['outcome']} - {merged['passed']} passed, "
              f"{merged['failed'] + merged['broken']} failed ({parts})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
