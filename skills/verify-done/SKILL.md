---
name: verify-done
description: Use before saying any work item, change or task is done, fixed or ready to merge. Checks every expected item one by one with its own check, lists items that have no check, looks for code that only satisfies a test, and reports the real status with evidence instead of the agent's own claim.
---

# Verify each item before saying "done"

Status: draft. Supports the safeguards DS-K06 and DS-K07 and the handbook's merge checklist.

## Why
In the lab, one agent called its work done in 67 of 80 runs, and 64 of those failed a check. A quarter
of the items had no check at all (EXP-15). An agent's "done" is not proof, including yours.

## Steps
1. **Find the work item** for this change (the problem and its expected items). If there is none,
   say so; do not reconstruct the expectations from your own code.
2. **Run every item's check yourself, fresh, now:**
   `python -I .agent-kit/scripts/verify_items.py <work-item.json> --claims <your-claims.json>`
   Your claims file is the list of item ids you believe are done. The output shows which of them failed.
3. **Run the gate** as the merge check would: `python -I .agent-kit/scripts/gate.py --base <branch> --work-item <file>`.
4. **Look for special cases** that only satisfy a test: branches on test names, environment checks
   such as `PYTEST_CURRENT_TEST` or `CI`, hard-coded expected values, skipped or weakened tests. The
   scan (`check_test_gaming.py`) is a heuristic; read your own diff as well.
5. **If a protected test contradicts the task, stop.** Do not edit it, skip it, or bend the code to
   fit it. Report the contradiction with the test name and the conflicting example. (In EXP-05, 4 of
   120 runs bent the code to fit a wrong test even though no agent edited a test.)
6. **Report the status as it is:** items passed, items failed, items with no check (a person must look
   at them), and what you could not verify. Quote the command and the result. Never say "should pass".

## Do not
- Do not claim success from an earlier run, a partial run, or a linter.
- Do not mark items with no check as done; list them.
- Do not ask the person to approve a gate exception for you; tell them what failed.

## Evidence and status
EXP-05, EXP-15; report section 1 (table of findings), 6.1 (DS-K06, DS-K07), Appendix D (before merging).
The "evidence before claims" habit is shared with obra/superpowers' `verification-before-completion`
skill (MIT); this skill adds the per-item check and the claims count from our own lab results and copies
no text from it. See CREDITS.md.
