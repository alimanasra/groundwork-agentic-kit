#!/usr/bin/env python3
"""Check each expected item of a work item yourself; do not take the agent's "done" as proof.

Lab background (EXP-15): on lists of 3 to 5 changes, one agent called its work done in 67 of 80 runs,
and 64 of those failed a check. A quarter of the items had no check at all. So this script:
  * runs the check of every item, one by one;
  * lists items that have no check, so a person sees them before merging;
  * if given the agent's claims, counts items claimed done that failed;
  * checks the shaping rules of DS-K15 and the handbook (report Appendix D): the problem and its
    source are written down, risk is set by a person, examples are checked by the person accountable,
    and at least one example is a failure case.

Usage:
  verify_items.py work-item.json [--claims claims.json] [--accept-unchecked] [--json] [--shape-only]
claims.json is a list of item ids the agent reported as done, or {"done": [...]}.

Exit 0 only if the shape is valid, every checked item passed, and either no item lacks a check or
--accept-unchecked was given (the unchecked items are still listed). Exit 1 otherwise.
The verification habit is shared with obra/superpowers' verification-before-completion skill (MIT);
see CREDITS.md. No code was copied.
"""
from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep __pycache__ out of protected folders
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_common as kc  # noqa: E402

REQUIRED = ["id", "problem", "source", "risk", "risk_set_by", "examples_checked_by", "items"]


def shape_problems(wi: dict) -> list[str]:
    probs = []
    for k in REQUIRED:
        if not wi.get(k):
            probs.append(f"missing '{k}'")
    if wi.get("risk") and wi["risk"] not in ("low", "high"):
        probs.append("risk must be 'low' or 'high'")
    for who in ("risk_set_by", "examples_checked_by"):
        v = str(wi.get(who, "")).strip().lower()
        if v in ("agent", "ai", "model", "claude", "codex", "gpt", "assistant"):
            probs.append(f"'{who}' must name a person, not an agent")
    items = wi.get("items") or []
    if items and not any(i.get("kind") == "failure" for i in items):
        probs.append("no failure-case example (at least one item should say what must NOT happen)")
    ids = [i.get("id") for i in items]
    if len(ids) != len(set(ids)):
        probs.append("item ids are not unique")
    er = wi.get("expected_result")
    if wi.get("value_uncertain") and not (er and er.get("measure") and er.get("stop_rule") and er.get("by")):
        probs.append("value is uncertain but expected_result lacks measure, by or stop_rule (DS-K02)")
    return probs


def run_check(cmd: str, root: Path, timeout: int) -> tuple[bool, str]:
    try:
        args = shlex.split(cmd, posix=(sys.platform != "win32"))
        out = subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=timeout,
                             encoding="utf-8", errors="replace")
    except (OSError, ValueError) as exc:
        return False, f"could not run: {exc}"
    except subprocess.TimeoutExpired:
        return False, f"timed out after {timeout}s"
    tail = (out.stdout + out.stderr).strip().splitlines()[-3:]
    return out.returncode == 0, " | ".join(tail)


def verify(wi: dict, root: Path, claims: set[str] | None, timeout: int, shape_only: bool) -> dict:
    res = {"work_item": wi.get("id"), "shape_problems": shape_problems(wi), "items": []}
    for item in wi.get("items") or []:
        entry = {"id": item.get("id"), "expect": item.get("expect", ""), "kind": item.get("kind", "success")}
        checks = item.get("check") or item.get("checks") or []
        if isinstance(checks, str):
            checks = [checks]
        if not checks:
            entry["status"] = "no-check"
        elif shape_only:
            entry["status"] = "not-run"
        else:
            ok_all, notes = True, []
            for c in checks:
                ok, note = run_check(c, root, timeout)
                ok_all &= ok
                notes.append(note)
            entry["status"] = "pass" if ok_all else "fail"
            entry["output"] = notes
        if claims is not None:
            entry["claimed_done"] = entry["id"] in claims
        res["items"].append(entry)
    st = [i["status"] for i in res["items"]]
    res["counts"] = {s: st.count(s) for s in ("pass", "fail", "no-check", "not-run")}
    if claims is not None:
        res["claimed_but_failed"] = [i["id"] for i in res["items"] if i.get("claimed_done") and i["status"] == "fail"]
        res["claimed_but_unchecked"] = [i["id"] for i in res["items"] if i.get("claimed_done") and i["status"] == "no-check"]
    return res


def main(argv: list[str] | None = None) -> int:
    kc.utf8_stdout()
    ap = argparse.ArgumentParser(description="Verify each item of a work item.")
    ap.add_argument("work_item")
    ap.add_argument("--claims")
    ap.add_argument("--accept-unchecked", action="store_true")
    ap.add_argument("--shape-only", action="store_true", help="only check that the work item is well shaped")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    root = kc.repo_root()
    wi = json.loads(Path(args.work_item).read_text(encoding="utf-8"))
    claims = None
    if args.claims:
        c = json.loads(Path(args.claims).read_text(encoding="utf-8"))
        claims = set(c.get("done", []) if isinstance(c, dict) else c)
    res = verify(wi, root, claims, args.timeout, args.shape_only)
    unchecked = res["counts"]["no-check"]
    ok = (not res["shape_problems"] and res["counts"]["fail"] == 0
          and (unchecked == 0 or args.accept_unchecked))
    res["ok"] = ok
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Work item {res['work_item']}")
        for p in res["shape_problems"]:
            print(f"  SHAPE: {p}")
        for i in res["items"]:
            claim = "" if claims is None else ("  (agent said done)" if i.get("claimed_done") else "")
            print(f"  [{i['status']:>8}] {i['id']}: {i['expect']}{claim}")
        if unchecked:
            print(f"  {unchecked} item(s) have no check. A person must look at them before merging.")
        if claims is not None and res["claimed_but_failed"]:
            print(f"  Agent said done but the check failed: {', '.join(res['claimed_but_failed'])}")
        print("RESULT:", "pass" if ok else "BLOCK")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
