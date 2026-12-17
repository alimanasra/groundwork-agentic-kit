# From research finding to kit component

Each row links a component of the kit to the rule in the final report R01 it implements, the rule's
label (D-0013), what stands behind it, and when to drop or loosen it. "Lab" means our own tests with AI
agents on small Python coding tasks; no real team took part.

| Report rule | Label | Kit component | Evidence | Drop or loosen it if |
|---|---|---|---|---|
| DS-K05 permissions set outside the agent; named person for irreversible actions | Safeguard | `guard.py` (`irreversible_actions`, `secrets`), `policy.json` `autonomy` | Engineering practice; one documented data loss (SY-C039) | Floor: never |
| DS-K06 agent cannot change tests or scoring; one hidden check; report contradicting tests | Safeguard | `guard.py` (`protected_paths`), `check_test_gaming.py`, `gate.py` hidden check, `verify-done` step 5 | EXP-05, EXP-13; SY-C071 | Floor: never |
| DS-K07 a check that really blocks, with exceptions logged | Safeguard | `gate.py` (named approver, ledger entry; refused for agents) | Engineering practice; not tested by us as blocking | Blocking proves no better than advising |
| DS-K12 outside skills treated as software | Safeguard | `skill-gate` | SY-C087 | Never for outside skills |
| DS-K10 / DS-M05 only reversible actions when nobody is reachable | Safeguard where agents act alone | `policy.json` `away_mode`, `guard.py` | Precaution, untested | Stalled work does more harm than it prevents |
| DS-K01 record signal, accept/decline, waits, release, verdict | Measure first | `ledger.py event`, `measure-flow` | Gap SY-G01 | – |
| DS-K03 full cost per verified result | Measure first | `ledger.py cost` | Gap SY-G06 | Hidden costs prove small |
| DS-K08 who started, wrote, checked, approved | Measure first | `ledger.py who`, `risk-review` | Judgement | Tool labels prove accurate |
| D-0012 delivery counted over all signals and accepted needs; customer group worse off reported first | Measure first | `ledger.py report`, `one-change` step 8 | Reasoning; brief's priorities | A baseline shows the share hardly moves while customers see changes |
| DS-K02 expected result and stop rule before uncertain work | Reasonable to try | `shape-work`, `verify_items.py` shape check | Judgement; SY-C015 | It stops no more ideas than building first |
| DS-K04 no targets on counts | Reasonable to try | `measure-flow`, ledger report text | Judgement | Targets go with better results |
| DS-K13 vendor-neutral records; re-test on model change | Reasonable to try | `retest.py`, `retest-on-change`, JSON/JSONL records, `AGENTS.md` | SY-M19, EXP-07 | A change of provider shows no difference |
| DS-K14 one writing agent per change | Reasonable to try | `AGENTS.md` rule 3, `delivery-cycle` | EXP-06, EXP-14, EXP-15; SY-S0397 | Work that splits cleanly shows a gain |
| DS-K15 link each change to the problem and checked examples | Reasonable to try | `shape-work`, `templates/work-item.json`, `gate.py` requires a work item | EXP-12, EXP-15 to EXP-17 (stronger model as writer) | People's examples bring nothing on real work |
| DS-K16 before a skill: nothing, note, script, better model | Reasonable to try | `skill-gate`, `evals/PLAN.md` | EXP-07 | Skills made this way do no better |
| DS-K18 review by risk; model review never the independent one; breach record | Reasonable to try (+ safeguard) | `risk-review` | EXP-02, EXP-03b; SY-C032 | People's reviews prove no more independent |
| "An agent's done is not proof" | Lab finding | `verify-done`, `verify_items.py --claims` | EXP-15: 64 of 67 "done" runs failed a check | Agents' claims prove reliable on your work |
| Loop rules (proposer does not own the test; pair measures; freeze model and spend; stop after two rounds) | Judgement | `one-change`, `templates/one-change.md` | Report section 9 | – |
| Separate design/QE/release agents held back unfinished work better but did not finish more | Lab finding | Kept as the blocking `gate.py`, not as extra agents | EXP-14, EXP-15 | A release check proves able to tell good work from bad |

Not implemented: DS-K11 (no waiting for meetings) and DS-K17 (work-in-progress limits) are team
practices; the ledger shows where they might apply. DS-M02, M03, M09 to M11 are "study only".
