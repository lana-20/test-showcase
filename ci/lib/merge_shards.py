#!/usr/bin/env python3
"""Combine a sharded suite's per-shard status files into the suite's one.

A suite with "shards" in site/suites.json runs as one CI job per shard. Each job
writes status/<suite>.shard-<id>.json (ci/lib/common.sh) and its own Allure
results, which land in one folder when the report job collects them. This
recounts the suite from those merged results, so the totals are the report's,
and keeps each shard's own counts under "shards".

A shard that wrote no status, because its job ended before the tests, makes the
suite an error, never a pass on the shard that did report. duration_ms is the
first shard's, the purchase: the one time that compares with the other suites.
tests_ms adds the shards' up: the time their tests took, though they ran at once.

  python3 ci/lib/merge_shards.py --status collected/status --results collected/allure-results
"""

from __future__ import annotations

import argparse
import json
import pathlib

from status import count, judge

SUITES = pathlib.Path(__file__).resolve().parents[2] / "site/suites.json"


def combine(suite: str, shards: list[dict], ran: dict[str, dict], results: pathlib.Path) -> dict:
    totals = count(results / suite)
    exit_code = next((s["exit_code"] for s in ran.values() if s["exit_code"]), 0)
    outcome, reason = judge(totals, exit_code)
    reported = sum(s["total"] for s in ran.values())
    if missing := [s["label"] for s in shards if s["id"] not in ran]:
        outcome, reason = "error", f"No report from the shard: {', '.join(missing)}. The results are incomplete."
    elif outcome == "passed" and reported != totals["total"]:
        outcome, reason = "error", f"The shards ran {reported} tests, but their merged results hold {totals['total']}."
    any_shard = next(iter(ran.values()))
    return {
        **any_shard, **totals,
        "suite": suite, "outcome": outcome, "exit_code": exit_code, "reason": reason,
        "duration_ms": ran.get(shards[0]["id"], {}).get("duration_ms"),
        "tests_ms": sum(s["tests_ms"] or 0 for s in ran.values()) or None,
        "finished_at": max(s["finished_at"] for s in ran.values()),
        "shards": [{"id": s["id"], **{k: ran[s["id"]][k] for k in ("outcome", "passed", "total", "duration_ms")}}
                   for s in shards if s["id"] in ran],
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--status", required=True, type=pathlib.Path)
    ap.add_argument("--results", required=True, type=pathlib.Path)
    args = ap.parse_args()
    for suite in json.loads(SUITES.read_text(encoding="utf-8"))["suites"]:
        files = {s["id"]: args.status / f"{suite['id']}.shard-{s['id']}.json" for s in suite.get("shards", [])}
        ran = {i: json.loads(f.read_text(encoding="utf-8")) for i, f in files.items() if f.exists()}
        if not ran:
            continue  # no shard reported: build_site.py says so
        merged = combine(suite["id"], suite["shards"], ran, args.results)
        (args.status / f"{suite['id']}.json").write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
        for i in ran:
            files[i].unlink()
        parts = ", ".join(f"{s['id']} {s['passed']}/{s['total']}" for s in merged["shards"])
        print(f"[shards] {suite['id']}: {merged['outcome']} - {merged['passed']}/{merged['total']} passed ({parts})"
              + (f" - {merged['reason']}" if merged["reason"] else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
