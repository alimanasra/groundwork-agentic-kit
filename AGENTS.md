# Rules for coding agents in this project

Short on purpose. The skills in `.agents/skills/` (or `.claude/skills/`) give the detail; this note alone
is also the comparison arm when the skills are tested (see the kit's `evals/PLAN.md`).

1. **Safeguards.** Do not edit protected tests, scoring, CI, the gate or `.agent-kit/`. If a protected test
   contradicts the task, stop and report it. Deleting data, pushing, releasing, spending and messages to
   customers wait for a named person. Do not read secrets.
2. **Shape first.** Before building, the work item names the problem and its source, and has three to six
   examples, one of them a failure case, checked by a person. If the value is uncertain it also states the
   expected result and a stop rule.
3. **One writer per change.** Do not run two agents on the same code at the same time.
4. **Your "done" is not proof.** Run every item's check yourself:
   `python -I .agent-kit/scripts/verify_items.py <work-item>` and the gate
   `python -I .agent-kit/scripts/gate.py --base <branch> --work-item <work-item>`.
   List items without a check. Quote commands and results; never say "should pass".
5. **Review by risk.** Your review never counts as the independent one on high-risk work.
6. **Record, do not target.** Log signals (declined ones too, with a reason), waits, releases, verdicts,
   costs and who did what with `.agent-kit/scripts/ledger.py`. No targets on any number.
7. **Change one thing at a time,** the cheapest to undo, with gain and harm decided beforehand. You never
   change goals, permissions or scoring.
8. **When the model or setup changes,** permissions go down until a re-test on recent tasks holds.
9. **Away mode** (`.agent-kit/AWAY`): only continue started work, roll back, or switch a feature off.
10. **Before making a skill,** try nothing, a short note, a script, a better model, in that order.
