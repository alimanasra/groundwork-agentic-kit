---
name: shape-work
description: Use before building anything non-trivial, when a need has been accepted but the expected behaviour, value or risk is not yet written down. Produces a work item with the problem and its source, an expected result and stop rule if the value is uncertain, and three to six concrete examples (one a failure case) for a person to check.
---

# Shape the work before building

Status: draft. Label "reasonable to try" (DS-K02, DS-K15). Not tested as a skill.

## Steps
1. **Write the problem in one or two sentences, with its source** (ticket, call, query, link). If you
   cannot name a source, stop and ask; do not invent a need.
2. **Is the value uncertain?** If yes, draft the expected result: what should change, how we will know,
   by when, and the rule that makes us stop. Example: "raise completed resets above 65% within 14 days
   of release; stop if they do not rise". A stop before building is a result, not a failure.
3. **Draft three to six examples of the expected behaviour.** Concrete inputs and outputs. At least
   one must be a failure case: what must NOT happen ("a used link is rejected"). Include accessibility
   for anything people see.
4. **Give each example a check** where one can exist (a test id or command). Leave `check` empty where
   none can; the gate will list it for a person.
5. **Leave risk to a person.** Propose "low" or "high" with a reason; a person sets `risk_set_by`.
6. **Hand the draft to the person accountable for the result** to check the examples. Do not fill
   `examples_checked_by` yourself. Save as a work item (`.agent-kit/templates/work-item.json` shape) and
   run `python -I .agent-kit/scripts/verify_items.py <file> --shape-only`.

## Who should write the examples
In the lab, examples written by a stronger model (Opus) raised small models' pass rate from 40% to 66%
on hard tasks, while examples written by the agent's own model did not help (38%) (EXP-17). Why is open:
the stronger model may judge better, know the libraries, or write the way the tests expect. So:
- prefer examples written or corrected by the person who understands the problem best;
- if an agent drafts them, prefer a stronger model than the one that will build, and have a person check;
- compare with the plain request on your own work before making this a habit.
On easier tasks a full specification did about as well as examples (EXP-16).

## Do not
- Do not pad the work item with requirements nobody asked for.
- Do not write examples from the code you plan to write; write them from the problem.

## Evidence and status
EXP-12, EXP-15 to EXP-17; report sections 6.1 (DS-K02, DS-K15), 7.1 steps 3 and 5, Appendix D. No
person wrote any examples in our tests, and no real team used this. Re-test when the model changes.
The idea of a written spec before building is common in spec-driven tools (for example github/spec-kit);
nothing was copied from them. See CREDITS.md.
