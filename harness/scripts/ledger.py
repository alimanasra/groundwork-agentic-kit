#!/usr/bin/env python3
"""Append-only records for measuring before changing (DS-K01, DS-K03, DS-K08; report 11.1 and 11.4).

Record kinds (one JSON object per line, never rewritten):
  event     item, kind = signal | accepted | declined | started | waiting | resumed | released |
            verdict | cancelled; optional reason, group (customer group), state (for waits),
            verdict = validated | not-validated | unclear
  cost      item, kind = model | human-hours | failed-attempt | rework, amount, unit
  who       item, role = started | wrote | checked | approved, actor, actor_type = human | agent
  incident  severity = severe | minor, customers_hit, optional item
  exception written by gate.py when a person lets a change through a failed gate

Commands:
  ledger.py event  ITEM KIND [--at ISO] [--reason R] [--group G] [--state S] [--verdict V]
  ledger.py cost   ITEM KIND AMOUNT [--unit U] [--note N]
  ledger.py who    ITEM ROLE ACTOR --type human|agent
  ledger.py incident --severity severe --customers-hit N [--item ITEM]
  ledger.py report [--day-h 28] [--as-of ISO] [--json]

The report follows the report's measurement rules: delivery by a fixed day H is counted twice, over all
customer signals and over accepted needs, because the second alone can look better when a team turns
customers away. The median time is shown only beside the delivered share. No targets are set.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.dont_write_bytecode = True  # keep __pycache__ out of protected folders
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_common as kc  # noqa: E402

EVENT_KINDS = ["signal", "accepted", "declined", "started", "waiting", "resumed", "released", "verdict", "cancelled"]
COST_KINDS = ["model", "human-hours", "failed-attempt", "rework"]
ROLES = ["started", "wrote", "checked", "approved"]


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_t(s: str) -> datetime:
    dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def ledger_path(root: Path, policy: dict) -> Path:
    return root / policy.get("ledger", {}).get("path", ".agent-kit/ledger.jsonl")


def append(path: Path, rec: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rec.setdefault("recorded_at", now_iso())
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def load(path: Path) -> list[dict]:
    if not path.exists():
        return []
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                sys.stderr.write(f"ledger line {n} is not JSON; skipped\n")
    return out


def report(recs: list[dict], day_h: int, as_of: datetime) -> dict:
    ev = defaultdict(lambda: defaultdict(list))
    groups = {}
    for r in recs:
        if r.get("t") == "event":
            ev[r["item"]][r["kind"]].append(r)
            if r.get("group"):
                groups.setdefault(r["item"], r["group"])
    first = lambda item, k: min((parse_t(e["at"]) for e in ev[item].get(k, [])), default=None)  # noqa: E731

    eligible, accepted_elig = [], []
    for item in ev:
        s = first(item, "signal")
        if s and s + timedelta(days=day_h) <= as_of:
            eligible.append(item)
            if first(item, "accepted"):
                accepted_elig.append(item)

    def delivered(item):
        s, rel = first(item, "signal"), first(item, "released")
        return bool(s and rel and rel - s <= timedelta(days=day_h))

    d_all = [i for i in eligible if delivered(i)]
    d_acc = [i for i in accepted_elig if delivered(i)]
    lead = [(first(i, "released") - first(i, "signal")).total_seconds() / 86400 for i in d_all]

    declined = [i for i in ev if first(i, "declined")]
    decl_by_group = Counter(groups.get(i, "unknown") for i in declined)
    decl_reasons_missing = [i for i in declined if not any(e.get("reason") for e in ev[i]["declined"])]

    waits = defaultdict(float)
    for item, kinds in ev.items():
        starts = sorted(kinds.get("waiting", []), key=lambda e: e["at"])
        ends = sorted(kinds.get("resumed", []), key=lambda e: e["at"])
        for w in starts:
            end = next((parse_t(e["at"]) for e in ends if parse_t(e["at"]) >= parse_t(w["at"])), as_of)
            waits[w.get("state", "unspecified")] += (end - parse_t(w["at"])).total_seconds() / 86400

    verdicts = Counter()
    for item in ev:
        for e in ev[item].get("verdict", []):
            verdicts[e.get("verdict", "unclear")] += 1

    costs = defaultdict(lambda: defaultdict(float))
    for r in recs:
        if r.get("t") == "cost":
            costs[r["kind"]][r.get("unit", "")] += float(r.get("amount", 0))

    who = defaultdict(lambda: defaultdict(list))
    for r in recs:
        if r.get("t") == "who":
            who[r["item"]][r["role"]].append(r)
    released = [i for i in ev if first(i, "released")]
    missing_prov = [i for i in released if not (who[i].get("wrote") and who[i].get("approved"))]
    agent_approved = [i for i in released if any(w.get("actor_type") == "agent" for w in who[i].get("approved", []))]

    accepted_all = [i for i in ev if first(i, "accepted")]
    severe = [r for r in recs if r.get("t") == "incident" and r.get("severity") == "severe"]
    exceptions = [r for r in recs if r.get("t") == "exception"]

    share = lambda a, b: None if not b else round(len(a) / len(b), 3)  # noqa: E731
    return {
        "as_of": as_of.isoformat(), "day_h": day_h,
        "delivery": {
            "eligible_signals": len(eligible), "delivered_of_signals": len(d_all),
            "share_of_signals": share(d_all, eligible),
            "eligible_accepted": len(accepted_elig), "delivered_of_accepted": len(d_acc),
            "share_of_accepted": share(d_acc, accepted_elig),
            "median_days_signal_to_release_of_delivered": round(statistics.median(lead), 2) if lead else None,
        },
        "declined": {"count": len(declined), "by_group": dict(decl_by_group),
                     "without_reason": decl_reasons_missing},
        "waits_days_by_state": {k: round(v, 2) for k, v in sorted(waits.items(), key=lambda kv: -kv[1])},
        "verdicts": dict(verdicts),
        "costs": {k: dict(v) for k, v in costs.items()},
        "safety": {"severe_incidents": len(severe), "customers_hit": sum(int(r.get("customers_hit", 0)) for r in severe),
                   "per_100_accepted": None if not accepted_all else round(100 * len(severe) / len(accepted_all), 2)},
        "provenance": {"released_without_writer_or_approver": missing_prov, "approved_by_agent": agent_approved},
        "gate_exceptions": len(exceptions),
    }


def print_report(r: dict) -> None:
    d = r["delivery"]
    print(f"Report as of {r['as_of']}, day H = {r['day_h']}")
    print(f"  Delivered by day H, of all customer signals : {d['delivered_of_signals']}/{d['eligible_signals']}"
          f"  ({d['share_of_signals']})")
    print(f"  Delivered by day H, of accepted needs       : {d['delivered_of_accepted']}/{d['eligible_accepted']}"
          f"  ({d['share_of_accepted']})")
    if d["median_days_signal_to_release_of_delivered"] is not None:
        print(f"  Median days signal->release, delivered only : {d['median_days_signal_to_release_of_delivered']}"
              "  (read only beside the shares above)")
    print(f"  Declined: {r['declined']['count']} by group {r['declined']['by_group']}")
    if r["declined"]["without_reason"]:
        print(f"    declined without a recorded reason: {r['declined']['without_reason']}")
    print(f"  Waits (days, by state): {r['waits_days_by_state']}")
    print(f"  Verdicts: {r['verdicts']}")
    print(f"  Costs: {r['costs']}")
    s = r["safety"]
    print(f"  Severe incidents: {s['severe_incidents']}, customers hit {s['customers_hit']}, per 100 accepted {s['per_100_accepted']}")
    p = r["provenance"]
    if p["released_without_writer_or_approver"]:
        print(f"  Released without a recorded writer or approver: {p['released_without_writer_or_approver']}")
    if p["approved_by_agent"]:
        print(f"  Approved by an agent (never the independent check for high risk): {p['approved_by_agent']}")
    print(f"  Gate exceptions logged: {r['gate_exceptions']}")
    print("  No targets are set on any of these (DS-K04).")


def main(argv: list[str] | None = None) -> int:
    kc.utf8_stdout()
    ap = argparse.ArgumentParser(description="Append-only delivery, cost and provenance records.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("event"); e.add_argument("item"); e.add_argument("kind", choices=EVENT_KINDS)
    e.add_argument("--at"); e.add_argument("--reason"); e.add_argument("--group"); e.add_argument("--state")
    e.add_argument("--verdict", choices=["validated", "not-validated", "unclear"])
    c = sub.add_parser("cost"); c.add_argument("item"); c.add_argument("kind", choices=COST_KINDS)
    c.add_argument("amount", type=float); c.add_argument("--unit", default="USD"); c.add_argument("--note")
    w = sub.add_parser("who"); w.add_argument("item"); w.add_argument("role", choices=ROLES)
    w.add_argument("actor"); w.add_argument("--type", dest="actor_type", choices=["human", "agent"], required=True)
    i = sub.add_parser("incident"); i.add_argument("--severity", choices=["severe", "minor"], required=True)
    i.add_argument("--customers-hit", type=int, default=0); i.add_argument("--item")
    r = sub.add_parser("report"); r.add_argument("--day-h", type=int); r.add_argument("--as-of")
    r.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    root = kc.repo_root()
    policy = kc.load_policy(root)
    path = ledger_path(root, policy)

    if args.cmd == "event":
        if args.kind == "declined" and not args.reason:
            ap.error("a 'declined' event needs --reason (report 7.1, step 2)")
        if args.kind == "verdict" and not args.verdict:
            ap.error("a 'verdict' event needs --verdict")
        if args.kind == "waiting" and not args.state:
            ap.error("a 'waiting' event needs --state (what it waits for)")
        rec = {"t": "event", "item": args.item, "kind": args.kind, "at": args.at or now_iso()}
        for k in ("reason", "group", "state", "verdict"):
            if getattr(args, k):
                rec[k] = getattr(args, k)
        append(path, rec)
    elif args.cmd == "cost":
        append(path, {"t": "cost", "item": args.item, "kind": args.kind, "amount": args.amount,
                      "unit": args.unit, **({"note": args.note} if args.note else {})})
    elif args.cmd == "who":
        append(path, {"t": "who", "item": args.item, "role": args.role, "actor": args.actor,
                      "actor_type": args.actor_type})
    elif args.cmd == "incident":
        append(path, {"t": "incident", "severity": args.severity, "customers_hit": args.customers_hit,
                      **({"item": args.item} if args.item else {}), "at": now_iso()})
    elif args.cmd == "report":
        day_h = args.day_h or int(policy.get("ledger", {}).get("day_h_default", 28))
        as_of = parse_t(args.as_of) if args.as_of else datetime.now(timezone.utc)
        rep = report(load(path), day_h, as_of)
        if args.json:
            print(json.dumps(rep, indent=2))
        else:
            print_report(rep)
        return 0
    print(f"recorded in {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
