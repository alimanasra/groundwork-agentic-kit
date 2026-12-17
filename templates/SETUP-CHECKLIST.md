# Setup checklist (do these as a person, not through the agent)

From report Appendix C (quick start) and section 6.1. The safeguards are ordinary engineering practice;
the rest is an untested proposal.

**Today**
- [ ] The agent has its own login, without access to production data.
- [ ] A fixed spending limit is set with the model provider.
- [ ] Protected tests live under `tests/protected/` (or edit `protected_paths` in `.agent-kit/policy.json`).
- [ ] A hidden check lives outside the repository, where the agent cannot read it. Set
      `AGENT_KIT_HIDDEN_TESTS` to its folder in the environment where the gate runs, not in the agent's.
- [ ] `gate.py` is a required check before merging (CI status check, or a hook the agent cannot skip).
- [ ] Deleting data, payments, releases and messages to customers wait for you (`guard.py` hook is on).
- [ ] The agent's environment sets `AGENT_KIT_ACTOR=agent` so the gate refuses exceptions from it.

**This week**
- [ ] Record four dates per need with `ledger.py`: signal, accepted or declined (with a reason), released, verdict.
- [ ] For uncertain work, write the expected result and the stop rule in the work item.
- [ ] For unclear work, write three to six examples, one of them a failure case, checked by the person accountable.
      Compare with the plain request on your own work.

**While you are away**
- [ ] Create `.agent-kit/AWAY` (or set `AGENT_KIT_AWAY=1`). New merges and commits on main then wait.
- [ ] Rehearse once in a test system.

**When the model or provider changes**
- [ ] Reduce the agent's permissions, then run `retest.py` on ten or so recent tasks with hidden checks.
- [ ] Widen permissions one step at a time as results hold.
