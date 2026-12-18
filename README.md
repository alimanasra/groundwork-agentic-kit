<p align="center">
  <img src="docs/graphics/banner.png" alt="Groundwork. Safeguards first. Then one change. Rules your coding agents read, checks they can't skip, and records that show what actually reached customers." width="100%">
</p>

<p align="center">
  <img alt="status: draft" src="https://img.shields.io/badge/status-draft-b73114?style=flat-square">
  <img alt="python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-063f89?style=flat-square">
  <img alt="no dependencies" src="https://img.shields.io/badge/dependencies-none-072e5c?style=flat-square">
  <img alt="vendor-neutral" src="https://img.shields.io/badge/vendor-neutral-f34a18?style=flat-square">
  <img alt="32 tests passing" src="https://img.shields.io/badge/tests-32%20passing-072e5c?style=flat-square">
</p>

<p align="center">
  <a href="#-quick-start"><b>Quick start</b></a> &nbsp;·&nbsp;
  <a href="#-how-it-works"><b>How it works</b></a> &nbsp;·&nbsp;
  <a href="#-day-to-day"><b>Day to day</b></a> &nbsp;·&nbsp;
  <a href="#-the-skills"><b>Skills</b></a> &nbsp;·&nbsp;
  <a href="#-limits"><b>Limits</b></a>
</p>

<p align="center">
  <a href="https://alimanasra.com/ideas/groundwork-agentic-kit"><img alt="Read the visual essay" src="https://img.shields.io/badge/read%20the-visual%20essay%20%E2%86%92-063f89?style=for-the-badge"></a>
  &nbsp;
  <a href="https://zenodo.org/records/25330684"><img alt="Full research on Zenodo" src="https://img.shields.io/badge/full%20research-zenodo%20%E2%86%92-b73114?style=for-the-badge"></a>
</p>

Groundwork puts research findings about AI coding agents into your development cycle. The story behind it is told
in the [visual essay](https://alimanasra.com/ideas/groundwork-agentic-kit), and the
[full research](https://zenodo.org/records/25330684) is on Zenodo. It has three parts:
**rules** your agents read, **checks** they can't skip, and **records** that show what reached your customers.

> [!IMPORTANT]
> **Groundwork is a draft.** The safeguards are ordinary engineering practice. Everything else is an untested
> proposal, based on lab tests with AI agents on small Python tasks run in December 2026. No real team took part.
> [evals/PLAN.md](evals/PLAN.md) sets out how to test it before you rely on it.

<br>

## ▰▰▰▰ Why it exists

The research found **no proof that any new way of working is better** when everyone has the same coding agents.
It did find a few things worth acting on now.

<p align="center"><img src="docs/graphics/findings.png" alt="Six findings, six rules. 64 of 67 runs that an agent called ready failed a check: check every item, not the claim. In 4 of 120 runs the agent bent the code to fit a wrong test: protect tests and report conflicts. Adding a second model found 197 planted bugs instead of 195, because models miss the same bugs: a model is never the independent review. 66% of attempts passed with examples written by a stronger model, against 40% with the request alone: use examples checked by a person. Unseen tasks solved fell from 24 to 20 of 50 after a skill was revised three times: try a note before a skill. Separate design, QE and release agents brought no gain in finished work, though they held back unfinished work better: one writer and one blocking gate." width="100%"></p>

<br>

## ▰▰▰▰ Quick start

**1 · Install into your project.** The installer never overwrites a file. Where a file already exists, it writes its
own version beside it with the suffix `.groundwork`.

```bash
git clone https://github.com/alimanasra/groundwork-agentic-kit
python -I groundwork-agentic-kit/harness/install.py /path/to/your-project --git-hooks
```

<details>
<summary>What gets added to your project</summary>

```text
your-project/
├── AGENTS.md                  rules every agent reads
├── .agent-kit/
│   ├── policy.json            what is protected, what needs a person
│   ├── scripts/               guard, gate, ledger, verify_items, retest, test-gaming scan
│   └── templates/             work item, one-change plan, skill record, setup checklist
├── .agents/skills/            8 skills (Agent Skills format)
├── .claude/skills/            the same skills, where Claude Code looks
├── .claude/settings.json      guard hook + AGENT_KIT_ACTOR=agent
└── .git/hooks/pre-commit      blocks test gaming by agents, warns people
```
</details>

**2 · Finish the setup yourself, not through the agent.** Work through
`.agent-kit/templates/SETUP-CHECKLIST.md`. Three steps matter most:

| | Do this | Why |
|:-:|---|---|
| **1** | Put protected tests in `tests/protected/`, or edit `protected_paths` in the policy | The agent can't change what it's judged by |
| **2** | Keep a hidden check outside the repository, and point `AGENT_KIT_HIDDEN_TESTS` at it where the gate runs | One check the agent can't see |
| **3** | Make `gate.py` a required check before merging, in CI or as a branch rule | So the gate really blocks |

**3 · Run the kit's own tests.**

```bash
cd groundwork-agentic-kit && python -I -m unittest discover -s tests -v
```

<br>

## ▰▰▰▰ How it works

<p align="center"><img src="docs/graphics/layers.png" alt="Three layers, each holds alone. 01, rules the agent reads: AGENTS.md and 8 skills. 02, checks it can't skip: guard.py, gate.py, the pre-commit hook and verify_items.py. 03, records that keep score: ledger.py and retest.py. One vendor-neutral policy.json feeds every check." width="100%"></p>

Layer 2 works even if the agent ignores layer 1. Here is what happens when an agent tries something:

<p align="center"><img src="docs/graphics/gate.png" alt="Cleared, blocked or held. Editing the feature is cleared by guard.py. Editing a protected test is blocked: report the conflict instead. Reading secrets is blocked. git push --force is held for a named person. When the agent says done, gate.py blocks because item I2 failed and I4 has no check. After the fix, the gate clears and a person checks I4, then reviews. Exceptions need a named person and are written to the ledger. In away mode only started work, rollbacks and switching features off are allowed." width="100%"></p>

<br>

## ▰▰▰▰ Day to day

<p align="center"><img src="docs/graphics/flightpath.png" alt="The flight path of one change, in ten stops: 01 signal, 02 accept or decline (a person decides, reason required), 03 expected result, 04 shape with 3 to 6 checked examples, 05 build with one writer and guard.py, 06 the gate (blocking check), 07 review by risk, 08 release, 09 watch with rollback at any time, 10 verdict: keep, change or stop. Stopping at any step is a result, not a failure." width="100%"></p>

All commands run as `python -I .agent-kit/scripts/<script> …`.

| Step | Skill | Command |
|---|---|---|
| A customer request comes in | `measure-flow` | `ledger.py event WI-7 signal --group smb` |
| It's declined | `measure-flow` | `ledger.py event WI-7 declined --reason "out of scope"` |
| Shape the work | `shape-work` | fill `templates/work-item.json`, then `verify_items.py wi.json --shape-only` |
| Build | `delivery-cycle` | `guard.py` checks every action automatically |
| Agent says "done" | `verify-done` | `verify_items.py wi.json --claims claims.json` |
| Before merging | `verify-done` | `gate.py --base main --work-item wi.json` |
| Review | `risk-review` | `ledger.py who WI-7 approved Dana --type human` |
| Release, then verdict | `measure-flow` | `ledger.py event WI-7 released` · `… verdict --verdict validated` |
| See where time goes | `measure-flow` | `ledger.py report --day-h 28` |
| Model upgrade | `retest-on-change` | `retest.py run …` then `retest.py compare old.json new.json` |
| Try a process change | `one-change` | fill `templates/one-change.md` before you start |
| Someone wants a new skill | `skill-gate` | fill `templates/skill-record.md` |


<details>
<summary><b>Example: the ledger report</b></summary>

```text
Report as of 2026-12-15, day H = 28
  Delivered by day H, of all customer signals : 1/2  (0.5)
  Delivered by day H, of accepted needs       : 1/1  (1.0)
  Median days signal->release, delivered only : 9.0  (read only beside the shares above)
  Declined: 1 by group {'enterprise': 1}
  Waits (days, by state): {'review': 2.0}
  Severe incidents: 0, customers hit 0, per 100 accepted 0.0
  No targets are set on any of these (DS-K04).
```

Delivery is counted twice on purpose. Counted only over accepted needs, a team can look faster just by turning
customers away.
</details>

<details>
<summary><b>Example: the gate</b></summary>

```text
[  ok] tests: 1 passed
[  ok] hidden-check: passed
[FAIL] test-gaming: skip-added tests/protected/test_calc.py
[FAIL] items: {'pass': 2, 'fail': 1, 'no-check': 1} unchecked: I4  agent said done but failed: I2
GATE: BLOCK
```

A person can let a change through with `--exception "<reason>" --approved-by "<name>"`. The exception is written to
the ledger. It is refused when the caller is an agent (`AGENT_KIT_ACTOR=agent`).
</details>

<details>
<summary><b>Away mode</b></summary>

Create `.agent-kit/AWAY`, or set `AGENT_KIT_AWAY=1`. While you're away, the agent may only continue work it
already started, roll back a release, or switch off a feature. New merges, and commits to main, wait for you.
</details>

<br>

## ▰▰▰▰ The skills

| Skill | Use it when |
|---|---|
| [`delivery-cycle`](skills/delivery-cycle/SKILL.md) | Starting any task. Covers the ten stops, who decides at each one, and what the agent may do |
| [`shape-work`](skills/shape-work/SKILL.md) | Before building. Write down the problem, its source and a stop rule, plus examples a person has checked |
| [`verify-done`](skills/verify-done/SKILL.md) | Before saying "done". Check each item, and list the items that have no check |
| [`risk-review`](skills/risk-review/SKILL.md) | During review. Match the review to the risk, and record a skipped high-risk review as a breach |
| [`measure-flow`](skills/measure-flow/SKILL.md) | Recording signals, waits, releases, verdicts and costs |
| [`one-change`](skills/one-change/SKILL.md) | Changing how the team works. Make one change, the cheapest one to undo |
| [`retest-on-change`](skills/retest-on-change/SKILL.md) | A new model, provider or setup |
| [`skill-gate`](skills/skill-gate/SKILL.md) | Before making or installing a skill |

### How much the agent may do

| Kind of work | Highest level |
|---|---|
| Summaries, drafts, research | **Draft**, for a person to edit |
| Ordinary low-risk code, unprotected tests and docs | **Draft**. It acts on its own only inside a study, with samples checked |
| Security, payments, personal data, regulated systems | **Suggest or draft only** |
| Deleting data, spending, messages to customers, sign-off | **A named person approves** |

### Using it with other agents

Nothing in the core names a vendor. Any agent that reads `AGENTS.md` and Agent Skills folders gets the rules and the
skills. To use the guard, call it from your agent's pre-action hook:

```bash
python -I .agent-kit/scripts/guard.py --command "<shell command>"   # exit 2 = blocked
python -I .agent-kit/scripts/guard.py --path <file> --write
```

It also reads the JSON hook format on stdin (`tool_name`, `tool_input`). The git pre-commit hook and `gate.py`
work no matter which agent made the change.

<br>

## ▰▰▰▰ Limits

| | |
|---|---|
| **Lab findings age** | They come from four models tested in December 2026. Re-test when your model changes |
| **The guard matches patterns** | It catches common mistakes, not a determined adversary. Keep real permissions (accounts, tokens, production access) outside the agent too |
| **The test-gaming scan is a heuristic** | A clean scan isn't proof. A person still reads the change |
| **It doesn't measure value** | It only makes it cheaper to record customer and business results |

## ▰▰▰▰ More

- [The visual essay](https://alimanasra.com/ideas/groundwork-agentic-kit) tells the story of the research and the kit, with interactive examples.
- [The full research](https://zenodo.org/records/25330684) on Zenodo is the paper (a preprint, not yet peer reviewed) with its study plans, run records and analysis code.
- [docs/MAPPING.md](docs/MAPPING.md) maps each research finding to the part of the kit built from it, the evidence behind it, and when to drop it.
- [evals/PLAN.md](evals/PLAN.md) sets out how to test whether the skills beat a plain note.
- [CREDITS.md](CREDITS.md) lists the open-source projects whose ideas shaped the kit, with commits and licences. No code was copied.
- `docs/graphics/src/` holds the sources for these graphics, in the style of the Groundwork website. Rebuild them with `sh render.sh`.
