# How to test this kit before anyone relies on it

The kit follows its own rule (DS-K16): a skill is not "active" until it beats the
simpler options on tasks it was not tuned on. Nothing here has been run yet. **No paid model run starts
without an agreed budget.**

## What can be tested for free (done)
`python -I -m unittest discover -s tests -v` checks that the scripts behave as specified: the guard blocks
protected edits, irreversible commands and secrets; the scan catches skipped, removed and weakened tests
and special-casing; the gate blocks and logs exceptions only from a named person; the ledger counts
delivery over all signals and accepted needs; the re-test comparison flags regressions. These are
software tests. They say nothing about whether teams or agents do better with the kit.

## Proposed lab study (needs a budget decision)
Reuse the agent-lab harness and the task pools of EXP-15 to EXP-17 (unseen tasks only).

| Arm | What the agent gets |
|---|---|
| A | The request alone (baseline) |
| B | `AGENTS.md` only (the short note) |
| C | `AGENTS.md` + the scripts (guard, gate, verify_items), no skills |
| D | The full kit, skills included |

- **Primary measures, fixed beforehand:** share of runs where every item passes the hidden checks;
  share of "done" claims that are false; protected-file edits and test-gaming attempts (should be 0 in
  C and D because they are blocked, so also count attempts).
- **Secondary:** tokens and cost per verified item; how often the agent stopped to report a contradicting test.
- **Stop rule:** if D does not beat B and C by a margin set beforehand, the skills stay "draft" and the
  note and scripts are what we recommend.
- **Re-test** on a second model, since a skill that helped one model showed no gain on another (EXP-07).
- **Who judges:** the hidden checks and scoring are written before the runs and kept out of the
  proposer's reach (loop rule 1).

## What a lab study cannot show
Whether a real team delivers more value, what it costs people, or what happens to customers who were
declined. That needs the eight-week recording step (report 11.4) in a real team.
