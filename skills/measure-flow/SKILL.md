---
name: measure-flow
description: Use when a customer signal arrives, a need is accepted or declined, work starts, waits, is released or gets a verdict, or when costs and people's hours should be recorded. Keeps append-only records of delivery, waits, cost and who did what, and produces the report that counts delivery over all customer signals as well as accepted needs.
---

# Measure before changing how people work

Status: draft. Label "measure first" (DS-K01, DS-K03, DS-K08).

## What to record, and when
| When | Command (`python -I .agent-kit/scripts/ledger.py ...`) |
|---|---|
| A signal arrives (ticket, call, alert) | `event ID signal --group <customer group>` |
| A need is accepted | `event ID accepted` |
| A need is declined | `event ID declined --reason "<why>"` (a reason is required) |
| Work starts | `event ID started` |
| Work waits on something | `event ID waiting --state <review / release / customer / outside team>` then `event ID resumed` |
| Released | `event ID released` |
| Verdict at the chosen time | `event ID verdict --verdict validated / not-validated / unclear` |
| Model spend, people's hours, failed attempts, rework | `cost ID model 0.19 --unit USD`, `cost ID human-hours 1.5 --unit h`, `cost ID failed-attempt 0.19` |
| Who started, wrote, checked, approved | `who ID wrote <name> --type agent` |
| A severe incident | `incident --severity severe --customers-hit N --item ID` |

Record failed attempts too. A gain without its costs misleads.

## Reading the report
`ledger.py report --day-h 28`
- **Delivery by day H is shown twice:** of all customer signals and of accepted needs. The second alone
  can look better when a team turns customers away.
- **The median time is shown only beside the delivered share.**
- **Declined requests by customer group:** look at who was turned away, not only at what shipped.
- **Severe incidents per 100 accepted needs:** counting per change hides harm when needs are split.

## Rules
- **Set no targets** on any of these numbers, and none on counts of changes or agent activity (DS-K04).
- **Eight weeks** is the report's proposal for finding out whether recording can be done at a fair cost.
  It is too short to see slow results. Do not delay an urgent safety fix for it.
- The ledger file is protected: write to it only through `ledger.py`, never by editing it.

## Evidence and status
Report 6.1 (DS-K01, DS-K03, DS-K04, DS-K08), 11.1, 11.4; decision D-0012 (delivery counted per customer
request, declined ones included). No study pairs the time from need to result with a business outcome
(gap SY-G01). Whether a team can keep these records at a fair cost is itself untested.
