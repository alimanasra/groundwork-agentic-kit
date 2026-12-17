#!/usr/bin/env python3
"""The blocking merge check (safeguard DS-K07, with DS-K06 and DS-K15).

Runs, in order, and fails if any step fails:
  1. the project's tests (policy gate.test_command);
  2. the hidden check the agent cannot see, if AGENT_KIT_HIDDEN_TESTS points to it (DS-K06);
  3. the test-gaming scan against --base (check_test_gaming.py);
  4. item-by-item verification of the work item (verify_items.py), because an agent's "done" is not proof.

Run it where the agent cannot change it: a git hook, CI, or by the person before merging. Use it as a
required status check so it really blocks.

A person may let a failed change through:  --exception "<reason>" --approved-by "<name>"
The exception is written to the ledger (DS-K07: exceptions are logged). It is refused when the
environment says the caller is an agent (AGENT_KIT_ACTOR=agent) or the approver is not named.

Exit 0 pass (or pass by logged exception), 1 block.
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep __pycache__ out of protected folders
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_common as kc  # noqa: E402
import check_test_gaming as ctg  # noqa: E402
import ledger as lg  # noqa: E402
import verify_items as vi  # noqa: E402

AGENT_NAMES = {"agent", "ai", "model", "claude", "codex", "gpt", "assistant", "bot"}


def run(cmd: str, root: Path, timeout: int) -> tuple[bool, str]:
    try:
        out = subprocess.run(shlex.split(cmd, posix=(sys.platform != "win32")), cwd=root, capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except (OSError, ValueError) as exc:
        return False, f"could not run '{cmd}': {exc}"
    except subprocess.TimeoutExpired:
        return False, f"'{cmd}' timed out after {timeout}s"
    tail = "\n".join((out.stdout + out.stderr).strip().splitlines()[-8:])
    return out.returncode == 0, tail


def main(argv: list[str] | None = None) -> int:
    kc.utf8_stdout()
    ap = argparse.ArgumentParser(description="Blocking merge gate.")
    ap.add_argument("--base", default=None, help="base revision for the test-gaming scan (e.g. main)")
    ap.add_argument("--work-item", help="work item JSON with expected items and their checks")
    ap.add_argument("--claims", help="agent's list of item ids it says are done")
    ap.add_argument("--accept-unchecked", action="store_true", help="items without a check are listed, not blocking")
    ap.add_argument("--require-hidden", action="store_true", help="block if no hidden check is configured")
    ap.add_argument("--skip-tests", action="store_true", help="skip step 1 (only when the work item checks cover it)")
    ap.add_argument("--exception", help="reason a person lets a failed change through")
    ap.add_argument("--approved-by", help="the named person approving the exception")
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    root = kc.repo_root()
    policy = kc.load_policy(root)
    g = policy.get("gate", {})
    steps = []

    # 1. tests
    if not args.skip_tests and g.get("test_command"):
        ok, tail = run(g["test_command"], root, args.timeout)
        steps.append({"step": "tests", "ok": ok, "detail": tail})

    # 2. hidden check
    hc = policy.get("hidden_checks", {})
    hidden = os.environ.get(hc.get("env_var", "AGENT_KIT_HIDDEN_TESTS"), "")
    if hidden and Path(hidden).exists():
        ok, tail = run(hc.get("command", "python -m pytest -q {path}").format(path=hidden), root, args.timeout)
        steps.append({"step": "hidden-check", "ok": ok, "detail": tail})
    else:
        steps.append({"step": "hidden-check", "ok": not args.require_hidden,
                      "detail": "no hidden check configured (DS-K06 asks for one the agent cannot see)"})

    # 3. test gaming
    try:
        diff = ctg.get_diff(root, args.base, None, False)
        findings = ctg.scan(ctg.parse_diff(diff), policy.get("protected_paths", {}).get("globs", []),
                            [policy.get("ledger", {}).get("path", ".agent-kit/ledger.jsonl")])
        allowed = ctg.approvals(root, args.base, None)
        blocking = set(g.get("test_gaming_blocks_on", ["high"]))
        bad = [f for f in findings if f["severity"] in blocking and f["rule"] not in allowed]
        steps.append({"step": "test-gaming", "ok": not bad,
                      "detail": "; ".join(f"{f['rule']} {f['path']}" for f in bad) or
                                f"{len(findings)} finding(s), none blocking"})
    except SystemExit as exc:
        steps.append({"step": "test-gaming", "ok": False, "detail": str(exc)})

    # 4. items
    if args.work_item:
        wi = json.loads(Path(args.work_item).read_text(encoding="utf-8"))
        claims = None
        if args.claims:
            c = json.loads(Path(args.claims).read_text(encoding="utf-8"))
            claims = set(c.get("done", []) if isinstance(c, dict) else c)
        res = vi.verify(wi, root, claims, args.timeout, False)
        unchecked = res["counts"]["no-check"]
        ok = not res["shape_problems"] and res["counts"]["fail"] == 0 and (unchecked == 0 or args.accept_unchecked)
        detail = f"{res['counts']}"
        if res["shape_problems"]:
            detail += " shape: " + "; ".join(res["shape_problems"])
        if unchecked:
            detail += " unchecked: " + ", ".join(i["id"] for i in res["items"] if i["status"] == "no-check")
        if claims is not None and res.get("claimed_but_failed"):
            detail += " agent said done but failed: " + ", ".join(res["claimed_but_failed"])
        steps.append({"step": "items", "ok": ok, "detail": detail})
    elif g.get("require_work_item", True):
        steps.append({"step": "items", "ok": False,
                      "detail": "no work item given; link each change to the problem and its examples (DS-K15)"})

    passed = all(s["ok"] for s in steps)
    outcome = "pass" if passed else "BLOCK"
    if not passed and args.exception:
        actor = os.environ.get("AGENT_KIT_ACTOR", "").lower()
        who = (args.approved_by or "").strip()
        if actor == "agent":
            print("Exception refused: the caller is an agent. A person must run the gate to approve an exception.")
        elif not who or who.lower() in AGENT_NAMES:
            print("Exception refused: name the person who approves it with --approved-by.")
        else:
            lg.append(lg.ledger_path(root, policy), {
                "t": "exception", "approved_by": who, "reason": args.exception,
                "work_item": args.work_item, "failed_steps": [s["step"] for s in steps if not s["ok"]]})
            outcome = "pass by logged exception"
            passed = True

    if args.json:
        print(json.dumps({"outcome": outcome, "steps": steps}, indent=2))
    else:
        for s in steps:
            print(f"[{'ok' if s['ok'] else 'FAIL':>4}] {s['step']}: {s['detail']}")
        print("GATE:", outcome)
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
