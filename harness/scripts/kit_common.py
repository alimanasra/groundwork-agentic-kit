"""Shared helpers for the Groundwork scripts. Standard library only.

Scripts are meant to be run with `python -I`. Isolated mode drops the script's own folder from
sys.path, so each script adds it back explicitly before importing this module.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def utf8_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def repo_root(start: str | os.PathLike | None = None) -> Path:
    """Project root: CLAUDE_PROJECT_DIR or AGENT_KIT_ROOT if set, else git top level, else cwd."""
    for var in ("AGENT_KIT_ROOT", "CLAUDE_PROJECT_DIR"):
        if os.environ.get(var):
            return Path(os.environ[var]).resolve()
    cwd = Path(start or os.getcwd()).resolve()
    try:
        out = subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=cwd, capture_output=True,
                             text=True, timeout=10)
        if out.returncode == 0 and out.stdout.strip():
            return Path(out.stdout.strip()).resolve()
    except (OSError, subprocess.SubprocessError):
        pass
    return cwd


def policy_path(root: Path | None = None) -> Path:
    if os.environ.get("AGENT_KIT_POLICY"):
        return Path(os.environ["AGENT_KIT_POLICY"])
    root = root or repo_root()
    installed = root / ".agent-kit" / "policy.json"
    if installed.exists():
        return installed
    return HERE.parent / "policy.json"


def load_policy(root: Path | None = None) -> dict:
    with open(policy_path(root), encoding="utf-8") as fh:
        return json.load(fh)


def glob_to_regex(glob: str) -> re.Pattern:
    """Translate a path glob with ** support into a regex over forward-slash relative paths."""
    glob = glob.replace("\\", "/")
    if glob.startswith("./"):
        glob = glob[2:]
    out = []
    i = 0
    while i < len(glob):
        c = glob[i]
        if glob.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif glob.startswith("**", i):
            out.append(".*")
            i += 2
        elif c == "*":
            out.append("[^/]*")
            i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        else:
            out.append(re.escape(c))
            i += 1
    return re.compile("^" + "".join(out) + "$", re.IGNORECASE if os.name == "nt" else 0)


def rel_path(path: str, root: Path) -> str | None:
    """Path relative to root, forward slashes. None if outside root."""
    p = Path(path)
    if not p.is_absolute():
        p = root / p
    try:
        rel = os.path.relpath(os.path.normpath(str(p)), str(root))
    except ValueError:  # different drive on Windows
        return None
    rel = rel.replace("\\", "/")
    if rel.startswith("../") or rel == "..":
        return None
    return rel


def matches_any(rel: str, globs: list[str]) -> str | None:
    for g in globs:
        if glob_to_regex(g).match(rel):
            return g
    return None


def read_hook_input() -> dict:
    """Read a PreToolUse-style JSON payload from stdin. Returns {} if stdin is empty or not JSON."""
    if sys.stdin is None or sys.stdin.isatty():
        return {}
    raw = sys.stdin.read()
    if not raw.strip():
        return {}
    try:
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def git(args: list[str], root: Path, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=check)


def current_branch(root: Path) -> str | None:
    out = git(["rev-parse", "--abbrev-ref", "HEAD"], root)
    return out.stdout.strip() if out.returncode == 0 else None


def away_mode_on(policy: dict, root: Path) -> bool:
    away = policy.get("away_mode", {})
    if os.environ.get(away.get("env_var", "AGENT_KIT_AWAY"), "") not in ("", "0", "false", "False"):
        return True
    flag = away.get("flag_file")
    return bool(flag) and (root / flag).exists()
