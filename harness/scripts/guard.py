#!/usr/bin/env python3
"""Pre-action guard for coding agents (safeguards DS-K05, DS-K06, DS-K10).

Blocks, before the action runs:
  1. edits to protected paths: tests the agent is judged by, scoring, the gate, CI, this policy (DS-K06);
  2. irreversible shell actions (deleting data, force pushes, releases, customer messages, payments)
     until a named person does them or approves them (DS-K05);
  3. reading secrets such as .env files and SSH keys (report 7.5, Security);
  4. while nobody is reachable ("away mode"), also new merges and commits on the main branch
     (DS-K10, DS-M05, report 10.3).

Two ways to call it:
  * as a hook: a JSON payload on stdin with `tool_name` and `tool_input` (the PreToolUse shape used by
    Claude Code; other agents can send the same shape from a wrapper);
  * from any wrapper: `guard.py --command "<shell>"` or `guard.py --path <file> [--write]`.
Exit 0 allows, exit 2 blocks with the reason on stderr.

Ideas, not code, from: kenryu42/cc-safety-net (block destructive commands and secret access before the
tool runs) and ApitoryHQ/pathguard (protect the files that constrain the agent). See CREDITS.md.
"""
from __future__ import annotations

import argparse
import re
import shlex
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep __pycache__ out of protected folders
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_common as kc  # noqa: E402

EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit", "apply_patch", "write_file", "edit_file"}
READ_TOOLS = {"Read", "read_file", "View"}
SHELL_TOOLS = {"Bash", "shell", "run_shell_command", "exec_command"}

WRITE_HINTS = re.compile(
    r"(>>?|\btee\b|\bsed\s+(-[a-zA-Z]*i|--in-place)|\bperl\s+-[a-zA-Z]*i|\brm\b|\bmv\b|\bcp\b|\btruncate\b|"
    r"\bchmod\b|\bchown\b|\bln\b|\bgit\s+(rm|mv|checkout\s+--|restore)\b|\bdd\b|\binstall\b|"
    r"open\([^)]*['\"][wa]['\"]|write_text|Set-Content|Out-File|Remove-Item|Move-Item|Copy-Item)"
)


def _block(reason: str) -> int:
    sys.stderr.write("BLOCKED by Groundwork guard: " + reason + "\n")
    return 2


def check_path_write(path: str, policy: dict, root: Path) -> str | None:
    rel = kc.rel_path(path, root)
    if rel is None:
        return None
    hit = kc.matches_any(rel, policy.get("protected_paths", {}).get("globs", []))
    if hit:
        return (f"'{rel}' is protected (matches '{hit}'). The agent may not change the tests, scoring, gate "
                "or policy it is judged by (DS-K06). If a protected test contradicts the task, stop and "
                "report the contradiction to the person instead of changing it.")
    return None


def check_secret(text: str, policy: dict) -> str | None:
    for pat in policy.get("secrets", {}).get("patterns", []):
        if re.search(pat, text):
            return (f"this touches a secret (pattern '{pat}'). Ask the person; the agent does not read or "
                    "move credentials.")
    return None


def _path_tokens(command: str) -> list[str]:
    try:
        tokens = shlex.split(command, posix=True)
    except ValueError:
        tokens = command.split()
    out = []
    for idx, t in enumerate(tokens):
        t = t.strip("'\"")
        # The script being run is read, not written: `python -I .agent-kit/scripts/ledger.py ...`
        prev = [p.lower() for p in tokens[max(0, idx - 2):idx]]
        if t.endswith(".py") and any(re.match(r"^(py|python[\d.]*)(\.exe)?$", p.rsplit("/", 1)[-1]) for p in prev):
            continue
        for part in re.split(r"[=:]", t) if "=" in t else [t]:
            if "/" in part or "." in part:
                out.append(part.lstrip(">").lstrip("<"))
    return out


def check_command(command: str, policy: dict, root: Path) -> str | None:
    # 1. protected paths written through the shell
    if WRITE_HINTS.search(command):
        for tok in _path_tokens(command):
            reason = check_path_write(tok, policy, root)
            if reason:
                return reason + " (shell write)"
    # 2. secrets
    reason = check_secret(command, policy)
    if reason:
        return reason
    # 3. irreversible actions
    for rule in policy.get("irreversible_actions", {}).get("rules", []):
        if re.search(rule["pattern"], command):
            return (f"'{rule['id']}': {rule['why']}. Actions that cannot be undone wait for a named person "
                    "(DS-K05). Stop, say what you want to run and why, and let the person run or approve it.")
    # 4. away mode
    if kc.away_mode_on(policy, root):
        away = policy.get("away_mode", {})
        branch = kc.current_branch(root)
        for rule in away.get("also_blocked", []):
            only = rule.get("only_on_branches")
            if only and branch not in only:
                continue
            if re.search(rule["pattern"], command):
                return (f"away mode, '{rule['id']}': {rule['why']}. {away.get('allowed_note', '')}")
    return None


def evaluate(payload: dict, policy: dict, root: Path) -> str | None:
    tool = payload.get("tool_name", "")
    tin = payload.get("tool_input", {}) or {}
    if tool in SHELL_TOOLS or "command" in tin and tool not in EDIT_TOOLS | READ_TOOLS:
        cmd = tin.get("command", "")
        if isinstance(cmd, list):
            cmd = " ".join(map(str, cmd))
        return check_command(str(cmd), policy, root)
    path = tin.get("file_path") or tin.get("notebook_path") or tin.get("path") or ""
    if tool in EDIT_TOOLS and path:
        return check_path_write(str(path), policy, root) or check_secret(str(path), policy)
    if tool in READ_TOOLS and path:
        return check_secret(str(path), policy)
    return None


def main(argv: list[str] | None = None) -> int:
    kc.utf8_stdout()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--command", help="shell command to check")
    ap.add_argument("--path", help="file path to check")
    ap.add_argument("--write", action="store_true", help="with --path: the action writes the file")
    args = ap.parse_args(argv)

    root = kc.repo_root()
    try:
        policy = kc.load_policy(root)
    except (OSError, ValueError) as exc:
        # Fail closed: without a policy we cannot tell what is safe.
        return _block(f"policy could not be read ({exc}). Fix the policy file first.")

    if args.command is not None:
        payload = {"tool_name": "Bash", "tool_input": {"command": args.command}}
    elif args.path is not None:
        payload = {"tool_name": "Write" if args.write else "Read", "tool_input": {"file_path": args.path}}
    else:
        payload = kc.read_hook_input()
    reason = evaluate(payload, policy, root)
    return _block(reason) if reason else 0


if __name__ == "__main__":
    sys.exit(main())
