#!/usr/bin/env python3
"""Re-test when a model, provider, tool or setup changes (DS-K13; report 13.1, the re-test rule).

The report's proposal (untested): take back some permissions, repeat a set of recent tasks with hidden
tests, compare with the old results, look at failures as well as successes, and widen permissions again
only as results hold. Refresh the set, because old tasks become familiar.

Commands:
  retest.py run --tasks tasks.json --label "<model/setup>" --out results.json
      tasks.json: [{"id": "...", "check": "<command>", "cwd": "<optional dir>", "added": "YYYY-MM-DD"}]
      Each task's check runs where the new agent's attempt was made (cwd). Exit code 0 = pass.
  retest.py compare OLD.json NEW.json [--assumed-failure-rate 0.1]
      Prints per-task changes and a recommendation. Exit 1 if any task that passed before now fails.

A small clean run is weak evidence: if one task in ten fails, ten clean results still happen about one
time in three (0.9^10 = 0.35). The comparison prints that chance for the set size used.
"""
from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.dont_write_bytecode = True  # keep __pycache__ out of protected folders
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_common as kc  # noqa: E402


def run_tasks(tasks: list[dict], label: str, timeout: int) -> dict:
    res = {"label": label, "run_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(), "results": {}}
    for t in tasks:
        cwd = Path(t.get("cwd") or ".")
        try:
            out = subprocess.run(shlex.split(t["check"], posix=(sys.platform != "win32")), cwd=cwd,
                                 capture_output=True, text=True, timeout=timeout)
            res["results"][t["id"]] = "pass" if out.returncode == 0 else "fail"
        except (OSError, ValueError, subprocess.TimeoutExpired):
            res["results"][t["id"]] = "fail"
    return res


def compare(old: dict, new: dict, p_fail: float) -> dict:
    o, n = old["results"], new["results"]
    common = sorted(set(o) & set(n))
    regress = [t for t in common if o[t] == "pass" and n[t] != "pass"]
    improved = [t for t in common if o[t] != "pass" and n[t] == "pass"]
    rate = lambda r, ids: round(sum(r[t] == "pass" for t in ids) / len(ids), 3) if ids else None  # noqa: E731
    k = len(common)
    chance_all_clean = round((1 - p_fail) ** k, 3) if k else None
    if regress:
        advice = "Keep the reduced permissions. Look at each regression before widening anything."
    elif k < 10:
        advice = "Too few shared tasks to judge. Add recent tasks before widening permissions."
    else:
        advice = ("No regression on this set. Widen permissions one step, keep watching, and refresh the set "
                  "next time.")
    return {"old": old.get("label"), "new": new.get("label"), "shared_tasks": k,
            "old_pass_rate": rate(o, common), "new_pass_rate": rate(n, common),
            "regressions": regress, "improvements": improved,
            "only_in_old": sorted(set(o) - set(n)), "only_in_new": sorted(set(n) - set(o)),
            "chance_all_clean_if_failure_rate": {"assumed": p_fail, "chance": chance_all_clean},
            "advice": advice}


def stale_tasks(tasks: list[dict], max_age_days: int = 180) -> list[str]:
    out = []
    for t in tasks:
        if t.get("added"):
            try:
                if (date.today() - date.fromisoformat(t["added"])).days > max_age_days:
                    out.append(t["id"])
            except ValueError:
                pass
    return out


def main(argv: list[str] | None = None) -> int:
    kc.utf8_stdout()
    ap = argparse.ArgumentParser(description="Re-test after a model or setup change.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run"); r.add_argument("--tasks", required=True); r.add_argument("--label", required=True)
    r.add_argument("--out", required=True); r.add_argument("--timeout", type=int, default=1800)
    c = sub.add_parser("compare"); c.add_argument("old"); c.add_argument("new")
    c.add_argument("--assumed-failure-rate", type=float, default=0.1); c.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.cmd == "run":
        tasks = json.loads(Path(args.tasks).read_text(encoding="utf-8"))
        res = run_tasks(tasks, args.label, args.timeout)
        Path(args.out).write_text(json.dumps(res, indent=2), encoding="utf-8")
        stale = stale_tasks(tasks)
        passed = sum(v == "pass" for v in res["results"].values())
        print(f"{passed}/{len(res['results'])} passed under '{args.label}'. Saved to {args.out}")
        if stale:
            print(f"Older than 180 days, consider replacing (old tasks become familiar): {', '.join(stale)}")
        return 0

    old = json.loads(Path(args.old).read_text(encoding="utf-8"))
    new = json.loads(Path(args.new).read_text(encoding="utf-8"))
    cmp_ = compare(old, new, args.assumed_failure_rate)
    if args.json:
        print(json.dumps(cmp_, indent=2))
    else:
        print(f"{cmp_['old']} -> {cmp_['new']}: {cmp_['shared_tasks']} shared tasks, pass rate "
              f"{cmp_['old_pass_rate']} -> {cmp_['new_pass_rate']}")
        if cmp_["regressions"]:
            print(f"  Passed before, fail now: {', '.join(cmp_['regressions'])}")
        if cmp_["improvements"]:
            print(f"  Failed before, pass now: {', '.join(cmp_['improvements'])}")
        ch = cmp_["chance_all_clean_if_failure_rate"]
        if ch["chance"] is not None:
            print(f"  If the true failure rate were {ch['assumed']}, an all-clean run of this size would still "
                  f"happen with chance {ch['chance']}.")
        print(f"  Advice: {cmp_['advice']}")
    return 1 if cmp_["regressions"] else 0


if __name__ == "__main__":
    sys.exit(main())
