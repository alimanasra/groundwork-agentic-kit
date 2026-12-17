<div align="center">

# 🧱 Groundwork

**Safeguards first. Measure. Then change one thing.**

Skills and a harness that put research findings about AI coding agents into your development cycle.

![status](https://img.shields.io/badge/status-draft-orange)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![deps](https://img.shields.io/badge/dependencies-none-brightgreen)
![vendor](https://img.shields.io/badge/vendor-neutral-lightgrey)
![tests](https://img.shields.io/badge/tests-32%20passing-brightgreen)

</div>

---

## Why it exists

Groundwork is built on a research project about how product teams should work when the same coding agents are
available to everyone. The research found **no proof that any new way of working is better.** It did find a few
things worth acting on now:

| What the research found | What Groundwork does about it |
|---|---|
| 🛑 Agents said "done" in 67 of 80 runs. 64 of those failed a check. | Checks **every item** separately and counts false "done" claims. |
| 🧪 Agents left the tests alone, but some changed the code to pass a wrong test. | **Protects** tests and scoring, and scans for skipped or weakened tests. |
| 👥 Different AI models missed the same bugs. | A model's review **never** counts as the independent review. |
| ✍️ Examples by a stronger model or a person helped. An agent's own examples didn't. | Asks for **3 to 6 examples, checked by a person**, before building. |
| 🔁 Results changed between model versions. | **Re-tests** whenever the model or setup changes. |
| 🧩 More agent roles didn't finish more work. | **One writing agent per change.** Unfinished work is caught by a gate, not by extra agents. |
| 📦 Revising a skill didn't help on new tasks. | **Before making a skill**, try nothing first, then a short note, a script, or a better model. |

> ⚠️ **Status: draft.** The safeguards are ordinary engineering practice. Everything else is an untested proposal
> from lab tests with AI agents on small Python tasks, run in December 2026. No real team took part. See
> [evals/PLAN.md](evals/PLAN.md) for how to test the kit before relying on it.

---

## How it works

Groundwork has three layers. Each one works even when the layer above it is ignored.

```mermaid
flowchart TB
    subgraph L1["📜 Layer 1 · Rules the agent reads"]
        A["AGENTS.md<br/>10 short rules"]
        S["8 skills<br/>loaded when needed"]
    end
    subgraph L2["🛡️ Layer 2 · Checks the agent can't skip"]
        G["guard.py<br/>runs before every action"]
        P["pre-commit hook<br/>test-gaming scan"]
        GT["gate.py<br/>blocking merge check"]
    end
    subgraph L3["📊 Layer 3 · Records"]
        LG["ledger.py<br/>delivery · waits · cost · who did what"]
        RT["retest.py<br/>after a model change"]
    end
    L1 --> L2 --> L3
    POL[("policy.json<br/>one vendor-neutral policy")] -.-> G & P & GT & LG
```

What happens when an agent tries something:

```mermaid
sequenceDiagram
    participant Ag as 🤖 Agent
    participant Gd as 🛡️ guard.py
    participant Gt as 🚦 gate.py
    participant Pe as 🧑 Person
    Ag->>Gd: edit src/reset.py
    Gd-->>Ag: ✅ allowed
    Ag->>Gd: edit tests/protected/test_reset.py
    Gd-->>Ag: ⛔ blocked: protected test. Report the conflict instead
    Ag->>Gd: git push --force
    Gd-->>Ag: ⛔ blocked: can't be undone, needs a named person
    Ag->>Gt: "done": run the gate
    Gt-->>Ag: ⛔ item I2 failed · item I4 has no check
    Ag->>Pe: I2 fails because … I4 needs a manual look
    Pe->>Gt: merge after fix (or a logged exception, with a name)
```

---

## Quick start

### 1. Install into your project

```bash
git clone https://github.com/alimanasra/groundwork-agentic-kit
python -I groundwork-agentic-kit/harness/install.py /path/to/your-project --git-hooks
```

The installer **never overwrites** a file. If a file already exists, it writes its own version beside it with the
suffix `.groundwork`, and you merge the two by hand.

```text
your-project/
├── AGENTS.md                  ← rules every agent reads
├── .agent-kit/
│   ├── policy.json            ← what is protected, what needs a person
│   ├── scripts/               ← guard, gate, ledger, verify_items, retest, test-gaming scan
│   └── templates/             ← work item, one-change plan, skill record, setup checklist
├── .agents/skills/            ← 8 skills (Agent Skills format)
├── .claude/skills/            ← same skills, where Claude Code looks
├── .claude/settings.json      ← guard hook + AGENT_KIT_ACTOR=agent
└── .git/hooks/pre-commit      ← blocks test gaming by agents, warns people
```

### 2. Finish the setup yourself, not through the agent

Work through `.agent-kit/templates/SETUP-CHECKLIST.md`. These three steps matter most:

- 🔒 Put protected tests in `tests/protected/`, or edit `protected_paths` in the policy.
- 🙈 Keep a **hidden check** outside the repository, and point `AGENT_KIT_HIDDEN_TESTS` at it where the gate runs.
- 🚦 Make `gate.py` a **required check** before merging, in CI or as a branch rule.

### 3. Run the tests

```bash
cd groundwork-agentic-kit
python -I -m unittest discover -s tests -v
```

---

## Day-to-day use

Every piece of work follows the same path, from a customer signal to a verified result:

```mermaid
flowchart LR
    S([📥 Signal]) --> D{Accept?}
    D -- no --> X[Declined<br/>+ reason]
    D -- yes --> E[🎯 Expected result<br/>+ stop rule]
    E --> SH[✍️ Shape<br/>3–6 examples]
    SH --> B[🔨 Build<br/>one writer]
    B --> C[🚦 Gate]
    C -- fail --> B
    C -- pass --> R[👀 Review<br/>by risk]
    R --> REL[🚀 Release]
    REL --> W[📈 Watch]
    W --> V{Verdict}
    V --> N([Keep · change · stop])
```

| Step | Skill | Command |
|---|---|---|
| 📥 A customer request comes in | `measure-flow` | `ledger.py event WI-7 signal --group smb` |
| ❌ It's declined | `measure-flow` | `ledger.py event WI-7 declined --reason "out of scope"` |
| ✍️ Shape the work | `shape-work` | fill `templates/work-item.json`, then `verify_items.py wi.json --shape-only` |
| 🔨 Build | `delivery-cycle` | `guard.py` checks every action automatically |
| ✅ Agent says "done" | `verify-done` | `verify_items.py wi.json --claims claims.json` |
| 🚦 Before merging | `verify-done` | `gate.py --base main --work-item wi.json` |
| 👀 Review | `risk-review` | `ledger.py who WI-7 approved Dana --type human` |
| 🚀 Release, then verdict | `measure-flow` | `ledger.py event WI-7 released` · `… verdict --verdict validated` |
| 📊 See where time goes | `measure-flow` | `ledger.py report --day-h 28` |
| 🔁 Model upgrade | `retest-on-change` | `retest.py run …` then `retest.py compare old.json new.json` |
| 🧪 Try a process change | `one-change` | fill `templates/one-change.md` before you start |
| 📦 Someone wants a new skill | `skill-gate` | fill `templates/skill-record.md` |

All commands are run as `python -I .agent-kit/scripts/<script> …`.

<details>
<summary><b>📊 Example: ledger report</b></summary>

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
<summary><b>🚦 Example: the gate</b></summary>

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
<summary><b>🌙 Away mode</b></summary>

Create `.agent-kit/AWAY`, or set `AGENT_KIT_AWAY=1`. While you're away, the agent may only continue work it
already started, roll back a release, or switch off a feature. New merges, and commits to main, wait for you.
</details>

---

## The skills

| | Skill | Use it when |
|---|---|---|
| 🗺️ | [`delivery-cycle`](skills/delivery-cycle/SKILL.md) | Starting any task: the 13 steps, who decides each one, and what the agent may do |
| ✍️ | [`shape-work`](skills/shape-work/SKILL.md) | Before building: the problem, its source, a stop rule, and examples checked by a person |
| ✅ | [`verify-done`](skills/verify-done/SKILL.md) | Before saying "done": check each item, and list the ones that have no check |
| 👀 | [`risk-review`](skills/risk-review/SKILL.md) | Reviewing: match the review to the risk, and record a skipped high-risk review as a breach |
| 📊 | [`measure-flow`](skills/measure-flow/SKILL.md) | Recording signals, waits, releases, verdicts and costs |
| 🧪 | [`one-change`](skills/one-change/SKILL.md) | Changing how the team works: one change, the cheapest to undo |
| 🔁 | [`retest-on-change`](skills/retest-on-change/SKILL.md) | A new model, provider or setup |
| 📦 | [`skill-gate`](skills/skill-gate/SKILL.md) | Before making or installing a skill |

## How much the agent may do

| Kind of work | Highest level |
|---|---|
| Summaries, drafts, research | 📝 Draft, for a person to edit |
| Ordinary low-risk code, unprotected tests and docs | 📝 Draft. Acts on its own only inside a study, with samples checked |
| Security, payments, personal data, regulated systems | 💡 Suggest or draft only |
| Deleting data, spending, messages to customers, sign-off | 🧑 A named person approves |

## Using it with other agents

Nothing in the core names a vendor. Any agent that reads `AGENTS.md` and Agent Skills folders gets the rules and
skills. For the guard, call it from your agent's pre-action hook:

```bash
python -I .agent-kit/scripts/guard.py --command "<shell command>"   # exit 2 = blocked
python -I .agent-kit/scripts/guard.py --path <file> --write
```

It also accepts the JSON hook format on stdin (`tool_name`, `tool_input`). The git pre-commit hook and `gate.py` work
no matter which agent made the change.

---

## Limits

- **Lab findings age.** They come from four models tested in December 2026. Re-test when your model changes.
- **The guard matches patterns.** It catches common mistakes, not a determined adversary. Keep real permissions,
  such as accounts, tokens and production access, outside the agent as well.
- **The test-gaming scan is a heuristic.** A clean scan isn't proof. A person still reads the change.
- **It doesn't measure value.** It only makes recording customer and business results cheaper.

## More

- [docs/MAPPING.md](docs/MAPPING.md): each research finding, the part of the kit built from it, the evidence, and when to drop it
- [evals/PLAN.md](evals/PLAN.md): how to test whether the skills beat a plain note
- [CREDITS.md](CREDITS.md): open-source projects whose ideas shaped this kit, with commits and licences (no code was copied)
