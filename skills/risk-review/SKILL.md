---
name: risk-review
description: Use when a change is ready for review, or when asked to review a change. Sets up review by risk - a model may give a first opinion, but a model's review never counts as the independent check on high-risk work - records who wrote, checked and approved the change, and records a skipped high-risk review as a breach.
---

# Review by risk

Status: draft. Label "reasonable to try" (DS-K18); the breach record is part of the safeguards.

## Steps
1. **Read the risk from the work item.** A person set it. High risk covers security, payments,
   personal data, regulated systems, data deletion and anything customers see that cannot be rolled
   back. If the risk looks wrong, say so; do not change it.
2. **Low risk:** you may give a first opinion. A named engineer approves. In a study only (DS-M02), an
   agent review may stand in for low-risk work, with samples checked.
3. **High risk:** a person who did not write the change reviews it, with the knowledge it needs
   (security, payments, ...). Your review can help, but it is never the independent one.
4. **When you review, look first for what tests cannot see:** whether the change does what the
   problem asked, special cases that only satisfy a test, permissions widened, data exposed, and
   anything the on-call people could not explain or undo.
5. **Record who did what**, human or agent:
   `python -I .agent-kit/scripts/ledger.py who <item> wrote <name> --type agent`
   `python -I .agent-kit/scripts/ledger.py who <item> approved <name> --type human`
6. **If a high-risk change merges without that review, record it as a breach** (`ledger.py incident
   --severity severe --item <id>`) and tell the person. Do not hide it to keep the numbers clean.
7. **In regulated scope** (for example EU financial firms under the full digital-resilience rules), the
   function that approves a change stays independent of those that request and build it. Ask the
   compliance team; this is not legal advice.

## Why a model's review is not independent
Four models missed the same planted bugs more often than chance, though each caught 89 to 98% of them.
Adding a second model found 197 of 199 instead of 195, and raised alarms on 42 of 44 clean changes
instead of 18 (EXP-03b). Nobody checked those alarms, and no people took part, so this does not show
that a person is more independent; it shows that models share blind spots.

## Evidence and status
EXP-02, EXP-03b; report 6.1 (DS-K08, DS-K18), 6.2 (DS-M01, DS-M02), 10.1, 10.4. Review is also for
understanding and teaching, not only finding bugs (SY-C032). Re-test when the model changes.
