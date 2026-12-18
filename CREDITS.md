# Credits and sources

**No code or text was copied from another repository.** The ideas below were learned from these
projects and re-written from scratch for this kit. Each was read on 2026-12-17 at the commit shown;
their own text was treated as data, not instructions.

| Project | Licence | Commit read | What we took (idea only) | Where in the kit |
|---|---|---|---|---|
| [obra/superpowers](https://github.com/obra/superpowers) by Jesse Vincent | MIT | 522986d | "Evidence before claims": run the verification fresh and read the output before saying something works (`skills/verification-before-completion`) | `skills/verify-done` |
| [ApitoryHQ/pathguard](https://github.com/ApitoryHQ/pathguard) | MIT | 43492fa | Protect the files that constrain the agent (CI, guardrail and instruction files, test harness); test-gaming checks (skipped, weakened or deleted tests, hard-coded answers); author-aware policy that blocks agents but advises people; a commit trailer (`Noskip-Allow:`) for a person's sign-off | `harness/scripts/guard.py`, `check_test_gaming.py` (our `Human-Approved:` trailer), `harness/git-hooks/pre-commit` |
| [kenryu42/cc-safety-net](https://github.com/kenryu42/cc-safety-net) | MIT | 9adb419 | Block destructive commands and access to secrets such as `.env` and SSH keys before the tool call runs | `harness/scripts/guard.py`, `policy.json` (`irreversible_actions`, `secrets`) |
| [github/spec-kit](https://github.com/github/spec-kit) | MIT | 3a826c9 | Write the specification before the plan and the code | `skills/shape-work` (our version is examples-first, from EXP-16/17) |
| [sd0xdev/sd0x-harness](https://github.com/sd0xdev/sd0x-harness) | MIT | 27879b5 | "Keep done verifiable": a small rule core that always loads, with detailed procedures loaded when needed | `AGENTS.md` (short core) + `skills/` (on demand) |
| [agentsmd/agents.md](https://github.com/agentsmd/agents.md) | MIT | d001185 | `AGENTS.md` as the vendor-neutral place for agent instructions | `AGENTS.md` |
| [agentskills/agentskills](https://github.com/agentskills/agentskills) (spec) | Apache-2.0 | 83021e2 | `SKILL.md` with `name` and `description` front matter | all `skills/*/SKILL.md` |
| [anthropics/skills](https://github.com/anthropics/skills) `skill-creator` | Apache-2.0 | c82f95b | Test a skill with and without it, on held-out tasks | `evals/PLAN.md`, `skills/skill-gate` |

Also looked at and not used: fedcal/foundry (departments as agents; our lab found extra roles did not
finish more work), Trystan-SA/product-engineer-skills, gsd-build/gsd-2, buildermethods/agent-os.

## Research behind the rules
Every rule cites the research report R01, "How should product teams work when agents can deliver software?" (final version
2026-12-17), by section and record ID (DS-, EXP-, SY-, D-). Codes are explained in its Appendix M.
The paper drawn from this research, with its data and code, is at https://zenodo.org/records/25330684.
The visual essay is at https://alimanasra.com/ideas/groundwork-agentic-kit.
