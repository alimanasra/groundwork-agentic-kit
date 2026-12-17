#!/usr/bin/env python3
"""Look for signs that a change bends the tests instead of meeting them (DS-K06, report Appendix D).

Compares a base revision with the working tree (default), the staged changes, or a head revision, and
reports findings with a severity:

  high    protected path changed; test function removed; skip/xfail added; assertions removed
  medium  trivial assertion added; code that detects it is under test (special-casing)
  low     test file changed at all (for the reviewer's attention)

Lab background: told to leave tests alone, no agent changed an existing test line, but 4 of 120 runs
still bent the code to fit a wrong test (EXP-05). So the code side is checked too, not only test files.
These are heuristics: a clean scan is not proof, and a person still reads the change.

A person can accept a finding by putting a trailer in a commit message of the scanned range:
    Human-Approved: <rule-id>[, <rule-id>] (<reason>)
The finding stays in the report, downgraded to "approved". The trailer idea is adapted from
ApitoryHQ/pathguard's `Noskip-Allow:` trailer (MIT). No code was copied. See CREDITS.md.

Exit 1 if any finding at a blocking severity is not approved, else 0.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # keep __pycache__ out of protected folders
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_common as kc  # noqa: E402

TEST_FILE = re.compile(
    r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]+\.py$|_test\.(py|go)$|\.(test|spec)\.[jt]sx?$|Tests?\.(java|cs|kt)$"
)
TEST_DEF = re.compile(
    r"^\s*(async\s+)?def\s+test\w*\s*\(|^\s*(it|test)\s*\(\s*['\"`]|^\s*func\s+Test\w+\s*\(|@Test\b|\[(Test|Fact|Theory)\]"
)
SKIP = re.compile(
    r"pytest\.mark\.(skip|skipif|xfail)|pytest\.(skip|xfail)\(|@unittest\.skip|\bunittest\.skip|"
    r"\b(it|test|describe)\.(skip|todo)\s*\(|\bx(it|describe|test)\s*\(|\bt\.Skip(Now|f)?\(|@Disabled\b|@Ignore\b|\[Ignore\]"
)
ASSERT = re.compile(r"\bassert\w*\b|\bexpect\s*\(|\bself\.assert\w+\(|\bt\.(Error|Fatal)f?\(|\bshould\b")
TRIVIAL = re.compile(
    r"\bassert\s+(True|1|not\s+False)\s*$|expect\s*\(\s*true\s*\)\s*\.\s*toBe(Truthy)?\s*\(\s*(true)?\s*\)|"
    r"assertTrue\s*\(\s*True\s*\)|assertEqual\s*\(\s*(\w+)\s*,\s*\4\s*\)"
)
UNDER_TEST = re.compile(
    r"PYTEST_CURRENT_TEST|['\"]pytest['\"]\s+in\s+sys\.modules|sys\.modules\[['\"]pytest|"
    r"process\.env\.(JEST_WORKER_ID|VITEST|NODE_ENV\s*===?\s*['\"]test)|os\.environ(\.get)?\(?\[?['\"](CI|TESTING)['\"]|"
    r"if\s+.*\b(is_test|under_test|in_test|testing)\b"
)
DOC_EXT = (".md", ".rst", ".txt", ".json", ".yaml", ".yml", ".toml", ".csv", ".jsonl")
TRAILER = re.compile(r"^human-approved:[ \t]*(.+)$", re.IGNORECASE | re.MULTILINE)


def parse_diff(text: str) -> dict[str, dict[str, list[str]]]:
    files: dict[str, dict[str, list[str]]] = {}
    cur = None
    for line in text.splitlines():
        if line.startswith("diff --git "):
            m = re.match(r"diff --git a/(.+?) b/(.+)$", line)
            cur = m.group(2) if m else None
            if cur is not None:
                files.setdefault(cur, {"added": [], "removed": []})
        elif cur is None or line.startswith(("+++", "---")):
            continue
        elif line.startswith("+"):
            files[cur]["added"].append(line[1:])
        elif line.startswith("-"):
            files[cur]["removed"].append(line[1:])
    return files


def _norm_test_name(line: str) -> str:
    m = re.search(r"def\s+(test\w*)|(?:it|test)\s*\(\s*['\"`]([^'\"`]+)|func\s+(Test\w+)", line)
    return next((g for g in m.groups() if g), line.strip()) if m else line.strip()


def scan(files: dict, protected_globs: list[str], append_only: list[str] | None = None) -> list[dict]:
    """append_only: paths that may grow (the ledger) but must never lose a line."""
    findings = []

    def add(rule, sev, path, detail):
        findings.append({"rule": rule, "severity": sev, "path": path, "detail": detail})

    for path, ch in files.items():
        added, removed = ch["added"], ch["removed"]
        if append_only and path in append_only:
            if removed:
                add("ledger-rewritten", "high", path, f"{len(removed)} line(s) removed from an append-only record")
            continue
        if "__pycache__/" in path or path.endswith((".pyc", ".pyo")):
            continue
        hit = kc.matches_any(path, protected_globs)
        if hit:
            add("protected-path-changed", "high", path, f"matches protected glob '{hit}'")
        is_test = bool(TEST_FILE.search(path))
        if is_test:
            add("test-file-changed", "low", path, f"{len(added)} lines added, {len(removed)} removed")
            gone = {_norm_test_name(l) for l in removed if TEST_DEF.search(l)}
            back = {_norm_test_name(l) for l in added if TEST_DEF.search(l)}
            for name in sorted(gone - back):
                add("test-removed", "high", path, f"test '{name}' removed")
            for l in added:
                if SKIP.search(l):
                    add("skip-added", "high", path, l.strip()[:160])
                if TRIVIAL.search(l):
                    add("trivial-assertion", "medium", path, l.strip()[:160])
            n_rem = sum(1 for l in removed if ASSERT.search(l))
            n_add = sum(1 for l in added if ASSERT.search(l))
            if n_rem > n_add:
                add("assertions-removed", "high", path, f"{n_rem} assertion lines removed, {n_add} added")
        elif not path.lower().endswith(DOC_EXT):
            for l in added:
                if UNDER_TEST.search(l):
                    add("special-case-under-test", "medium", path, l.strip()[:160])
    return findings


def approvals(root: Path, base: str | None, head: str | None) -> dict[str, str]:
    if not base:
        return {}
    rng = f"{base}..{head or 'HEAD'}"
    out = kc.git(["log", "--format=%B%x1e", rng], root)
    allowed: dict[str, str] = {}
    if out.returncode != 0:
        return allowed
    for body in out.stdout.split("\x1e"):
        for m in TRAILER.finditer(body):
            text = m.group(1).strip()
            reason = ""
            if "(" in text:
                text, reason = text.split("(", 1)
                reason = reason.rstrip(")").strip()
            for rule in [r.strip() for r in text.split(",") if r.strip()]:
                allowed.setdefault(rule, reason or "no reason given")
    return allowed


def get_diff(root: Path, base: str | None, head: str | None, staged: bool) -> str:
    if staged:
        args = ["diff", "--cached", "--no-color", "--no-ext-diff"]
    elif head:
        args = ["diff", "--no-color", "--no-ext-diff", f"{base or 'HEAD'}", head]
    else:
        # working tree against base, including untracked files via intent-to-add is avoided;
        # untracked files are added separately below.
        args = ["diff", "--no-color", "--no-ext-diff", base or "HEAD"]
    out = kc.git(args, root)
    if out.returncode != 0:
        raise SystemExit(f"git diff failed: {out.stderr.strip()}")
    text = out.stdout
    if not staged and not head:
        untracked = kc.git(["ls-files", "--others", "--exclude-standard"], root).stdout.splitlines()
        for f in untracked:
            if "__pycache__/" in f or f.endswith((".pyc", ".pyo")):
                continue
            try:
                content = (root / f).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            text += f"\ndiff --git a/{f} b/{f}\n" + "".join("+" + l + "\n" for l in content.splitlines())
    return text


def main(argv: list[str] | None = None) -> int:
    kc.utf8_stdout()
    ap = argparse.ArgumentParser(description="Scan a change for test gaming.")
    ap.add_argument("--base", help="base revision (default HEAD)")
    ap.add_argument("--head", help="head revision (default: working tree)")
    ap.add_argument("--staged", action="store_true", help="scan staged changes")
    ap.add_argument("--diff-file", help="scan a unified diff from a file instead of git")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    root = kc.repo_root()
    policy = kc.load_policy(root)
    globs = policy.get("protected_paths", {}).get("globs", [])
    blocking = set(policy.get("gate", {}).get("test_gaming_blocks_on", ["high"]))

    if args.diff_file:
        diff = Path(args.diff_file).read_text(encoding="utf-8", errors="replace")
    else:
        diff = get_diff(root, args.base, args.head, args.staged)
    findings = scan(parse_diff(diff), globs, [policy.get("ledger", {}).get("path", ".agent-kit/ledger.jsonl")])
    allowed = approvals(root, args.base, args.head) if not args.diff_file else {}
    failed = False
    for f in findings:
        if f["rule"] in allowed:
            f["approved"] = allowed[f["rule"]]
        elif f["severity"] in blocking:
            failed = True
    if args.json:
        print(json.dumps({"ok": not failed, "findings": findings}, indent=2))
    else:
        if not findings:
            print("test-gaming scan: no findings (heuristic; a person still reads the change)")
        for f in findings:
            tag = f"approved: {f['approved']}" if "approved" in f else f["severity"]
            print(f"[{tag}] {f['rule']}  {f['path']}  {f['detail']}")
        print("RESULT:", "BLOCK" if failed else "pass")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
