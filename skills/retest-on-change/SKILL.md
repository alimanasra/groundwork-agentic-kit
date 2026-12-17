---
name: retest-on-change
description: Use when the coding model, provider, agent tool, skill set or harness setup changes, or on a regular schedule even without a change. Reduces the agent's permissions, re-runs a set of recent tasks with hidden checks, compares with the previous results, and widens permissions only as results hold.
---

# Re-test whenever a model or setup changes

Status: draft. Label "reasonable to try" (DS-K13). The re-test rule is the report's proposal; it has not
been tried, and we never tried switching vendors.

## Why
Published results appear to have changed between model generations (SY-M19). In our tests a skill that
helped one model showed no detected gain on another (EXP-07). Treat any lab figure as expired once its
model has been replaced.

## Steps
1. **Take back some permissions first** (for example from L3 to L2 in `.agent-kit/policy.json`). A
   person does this; the agent may not change the policy.
2. **Pick ten or more recent tasks** that have hidden checks the agent cannot see. Replace tasks older
   than about six months: old tasks become familiar.
3. **Let the new setup attempt each task** in its own folder, then run:
   `python -I .agent-kit/scripts/retest.py run --tasks tasks.json --label "<model + setup>" --out new.json`
4. **Compare:** `python -I .agent-kit/scripts/retest.py compare old.json new.json`. Look at failures as well
   as successes, and at what each failure would have cost.
5. **Widen permissions one step at a time** as results hold. Any regression: keep the reduced permissions
   and look at each one first.
6. **Sample now and then even without a change:** a hosted model can behave differently under the same name.

## Reading a clean run
A small clean run is weak evidence. If one task in ten fails, ten clean results still happen about one
time in three (0.9^10 = 0.35). The compare command prints this chance for your set size.

## Keep steps vendor-neutral
Describe each step by what goes in, what comes out, what the agent may do and what proves it is done.
Keep records free of one vendor's formats, so they survive a change of provider.

## Evidence and status
Report 6.1 (DS-K13), 6.4, 10.2 (a new model starts with fewer permissions), 13.1, Appendix C.
