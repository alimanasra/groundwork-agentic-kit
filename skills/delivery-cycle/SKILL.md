---
name: delivery-cycle
description: Use at the start of any product or coding task in a project that has Groundwork installed (.agent-kit/ exists). Maps the task to the 13 steps from customer signal to verified result, says what the agent may do at each step, which kit skill or script applies, and what proof each step needs.
---

# Delivery cycle: from signal to verified result

Status: draft. This encodes a proposal from the research report (sections 6, 7 and 10). Apart from the
safeguards, which are ordinary engineering practice, no team has tested it.

## First, three rules that hold at every step
1. **Safeguards are not optional.** Do not try to get around `.agent-kit/scripts/guard.py`, protected
   tests, or the gate. If a rule blocks you, stop and tell the person what you wanted to do and why.
2. **Your "done" is not proof.** Every expected item is checked one by one (skill `verify-done`).
3. **One writer per change.** Do not run two agents that change the same code at the same time.

## The steps

| Step | What happens | Who decides | You may | Proof it is done | Kit help |
|---|---|---|---|---|---|
| 1 Signal | A ticket, call or alert is stored with its source | Product manager | Collect and sort | Stored with a link | `ledger.py event ID signal` |
| 2 Accept or decline | Weekly, or at once if urgent | Product manager | Suggest | Time recorded; a reason for each "no" | `ledger.py event ID accepted|declined --reason` |
| 3 Expected result | If value is uncertain: measure, time limit, stop rule | Product manager | Draft | Written before building | skill `shape-work` |
| 4 Check before building | Interview, prototype, query | Researcher or PM | Prepare, summarise with raw data | Result recorded; may end here | `ledger.py event ID cancelled --reason` is a result |
| 5 Shape | Problem, a few examples, risk | Engineer with PM | Draft | Examples checked by a person | skill `shape-work`, `templates/work-item.json` |
| 6 Pull | Start only if there is room | Engineer | Nothing | Open work counted | `ledger.py event ID started` |
| 7 Build | One writer per change | Engineer | Up to the permitted level (policy `autonomy`) | Change linked to the need | work item id in the commit message |
| 8 Check | Tests and scans that block | Engineer | Run them, never change them | Pass recorded | `gate.py`, skill `verify-done` |
| 9 Review | By risk | Named reviewer | First opinion on low-risk work | Approval, and who gave it | skill `risk-review`, `ledger.py who` |
| 10 Merge and release | When ready, in small steps | Engineer or operations | Roll back at any time | Release time recorded | `ledger.py event ID released` |
| 11 Watch | Errors, limits | Operations | Roll back, switch off | Window passed without a breach | `ledger.py incident` |
| 12 Verdict | At the chosen time | Product manager | Work out the measure | Validated, not, or unclear | `ledger.py event ID verdict --verdict` |
| 13 Next | Keep, change, stop or retire | Product manager | Suggest | Decision recorded | skill `one-change` |

Cancelling is allowed at any point; the item and its cost stay on record. Nothing is cancelled for age
alone. When speed and results conflict, show both and let the accountable person decide.

## How much you may do (report 10.2)
- Summaries, drafts, research that decides what is built: draft for a person to edit (L2).
- Tests and docs that are not protected; ordinary low-risk code: L2 (L3 only inside a study).
- Security, payments, personal data, regulated systems: suggest or draft only (L1 to L2).
- Deleting data, spending, messages to customers, sign-off: only with a named person's approval.
- If a new model is in use, start with fewer permissions (skill `retest-on-change`).

## When the person is away (`.agent-kit/AWAY` exists or `AGENT_KIT_AWAY` is set)
Continue work already started, roll back a release, switch a feature off. New merges, releases and
deletions wait. Only prepared messages go out. Wake the person for a suspected data breach or an outage
that a rollback did not fix.

## Where this guide is thin
Customers, discovery, design, accessibility, support, security, privacy and people's jobs have little or
no evidence behind them. Before and after a change, ask: who asked and was declined? Which group is worse
off? Can the people on call explain and undo this code? What can the agent read that a stranger wrote?

## Evidence and status
Report sections 6 to 10 and Appendix D. Separate design, QE and release agents did not finish more work
in the lab (EXP-14, EXP-15), but they held back unfinished work better; the kit keeps that hold-back as a
blocking gate script instead of extra agents. Two agents on overlapping changes did much worse than one
on a benchmark built to collide [SY-S0397]. Re-test this skill whenever the model changes.
