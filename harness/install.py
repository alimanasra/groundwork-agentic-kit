#!/usr/bin/env python3
"""Install Groundwork into a project. Never overwrites an existing file.

  python -I install.py TARGET_REPO [--dry-run] [--no-claude] [--no-agents-dir] [--git-hooks]

Puts in the target:
  .agent-kit/policy.json, .agent-kit/scripts/*.py, .agent-kit/templates/*   (vendor-neutral core)
  .agents/skills/<skill>/SKILL.md      (Agent Skills format, for any agent that reads it)
  .claude/skills/<skill>/SKILL.md      (same files, where Claude Code looks)       unless --no-claude
  .claude/settings.json                (guard hook + AGENT_KIT_ACTOR=agent)          unless --no-claude
  AGENTS.md                            (the short note every agent reads)
  .git/hooks/pre-commit                (test-gaming scan of staged changes)          with --git-hooks
When a file already exists, the kit's version is written beside it with the suffix ".groundwork"
and you merge it by hand.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent


def plan(target: Path, claude: bool, agents_dir: bool, git_hooks: bool) -> list[tuple[Path, Path]]:
    pairs = [(KIT / "harness" / "policy.json", target / ".agent-kit" / "policy.json")]
    for f in sorted((KIT / "harness" / "scripts").glob("*.py")):
        pairs.append((f, target / ".agent-kit" / "scripts" / f.name))
    for f in sorted((KIT / "templates").glob("*")):
        pairs.append((f, target / ".agent-kit" / "templates" / f.name))
    for skill in sorted(p for p in (KIT / "skills").iterdir() if p.is_dir()):
        for f in sorted(skill.rglob("*")):
            if f.is_file():
                rel = f.relative_to(KIT / "skills")
                if agents_dir:
                    pairs.append((f, target / ".agents" / "skills" / rel))
                if claude:
                    pairs.append((f, target / ".claude" / "skills" / rel))
    pairs.append((KIT / "AGENTS.md", target / "AGENTS.md"))
    if claude:
        pairs.append((KIT / "harness" / "claude" / "settings.json", target / ".claude" / "settings.json"))
    if git_hooks:
        pairs.append((KIT / "harness" / "git-hooks" / "pre-commit", target / ".git" / "hooks" / "pre-commit"))
    return pairs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Install Groundwork into a project.")
    ap.add_argument("target")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-claude", action="store_true")
    ap.add_argument("--no-agents-dir", action="store_true")
    ap.add_argument("--git-hooks", action="store_true")
    args = ap.parse_args(argv)
    target = Path(args.target).resolve()
    if not target.is_dir():
        print(f"not a folder: {target}")
        return 1
    if args.git_hooks and not (target / ".git").is_dir():
        print("--git-hooks needs a git repository with a .git folder")
        return 1
    side = []
    for src, dst in plan(target, not args.no_claude, not args.no_agents_dir, args.git_hooks):
        out = dst
        if dst.exists():
            out = dst.with_name(dst.name + ".groundwork")
            side.append(out)
        print(("would write " if args.dry_run else "write ") + str(out.relative_to(target)))
        if not args.dry_run:
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, out)
            if out.parent.name == "hooks" or out.suffix == ".py":
                out.chmod(out.stat().st_mode | 0o111)
    if side:
        print("\nThese already existed; the kit's version is beside them. Merge by hand:")
        for s in side:
            print("  " + str(s.relative_to(target)))
    print("\nNext: read .agent-kit/templates/SETUP-CHECKLIST.md and set the hidden check outside the agent's reach.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
