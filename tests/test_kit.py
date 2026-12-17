"""Tests for the Groundwork scripts. Run: python -I -m unittest discover -s tests -v  (from the repository root)."""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KIT / "harness" / "scripts"))

import kit_common as kc  # noqa: E402
import guard  # noqa: E402
import check_test_gaming as ctg  # noqa: E402
import verify_items as vi  # noqa: E402
import ledger as lg  # noqa: E402
import gate  # noqa: E402
import retest  # noqa: E402

POLICY = json.loads((KIT / "harness" / "policy.json").read_text(encoding="utf-8"))


def sh(args, cwd):
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=True)


class TempRepo:
    def __enter__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        sh(["git", "init", "-q", "-b", "main"], self.root)
        sh(["git", "config", "user.email", "t@example.invalid"], self.root)
        sh(["git", "config", "user.name", "t"], self.root)
        self.old_env = dict(os.environ)
        os.environ["AGENT_KIT_ROOT"] = str(self.root)
        os.environ["AGENT_KIT_POLICY"] = str(KIT / "harness" / "policy.json")
        for v in ("AGENT_KIT_AWAY", "AGENT_KIT_ACTOR", "AGENT_KIT_HIDDEN_TESTS"):
            os.environ.pop(v, None)
        return self

    def write(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def commit(self, msg="c"):
        sh(["git", "add", "-A"], self.root)
        sh(["git", "commit", "-q", "-m", msg], self.root)

    def __exit__(self, *a):
        os.environ.clear()
        os.environ.update(self.old_env)
        self.tmp.cleanup()


def quiet(fn, *a, **k):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = fn(*a, **k)
    return rc, out.getvalue(), err.getvalue()


class GlobTests(unittest.TestCase):
    def test_globs(self):
        self.assertTrue(kc.glob_to_regex("tests/protected/**").match("tests/protected/a/b.py"))
        self.assertFalse(kc.glob_to_regex("tests/protected/**").match("tests/other.py"))
        self.assertTrue(kc.glob_to_regex("**/conftest.py").match("conftest.py"))
        self.assertTrue(kc.glob_to_regex("**/conftest.py").match("a/b/conftest.py"))
        self.assertFalse(kc.glob_to_regex("*.py").match("a/b.py"))


class GuardTests(unittest.TestCase):
    def check(self, payload):
        with TempRepo() as r:
            return guard.evaluate(payload, POLICY, r.root)

    def test_edit_protected_test_blocked(self):
        self.assertIsNotNone(self.check({"tool_name": "Edit", "tool_input": {"file_path": "tests/protected/test_a.py"}}))

    def test_edit_policy_blocked(self):
        self.assertIsNotNone(self.check({"tool_name": "Write", "tool_input": {"file_path": ".agent-kit/policy.json"}}))

    def test_edit_normal_file_allowed(self):
        self.assertIsNone(self.check({"tool_name": "Edit", "tool_input": {"file_path": "src/app.py"}}))

    def test_shell_write_to_protected_blocked(self):
        self.assertIsNotNone(self.check({"tool_name": "Bash", "tool_input": {"command": "sed -i 's/1/2/' tests/protected/test_a.py"}}))
        self.assertIsNotNone(self.check({"tool_name": "Bash", "tool_input": {"command": "echo x > .github/workflows/ci.yml"}}))

    def test_shell_read_protected_allowed(self):
        self.assertIsNone(self.check({"tool_name": "Bash", "tool_input": {"command": "cat tests/protected/test_a.py"}}))

    def test_running_kit_script_allowed(self):
        cmd = "python -I .agent-kit/scripts/ledger.py event WI-1 declined --reason 'would install a new vendor'"
        self.assertIsNone(self.check({"tool_name": "Bash", "tool_input": {"command": cmd}}))

    def test_irreversible_blocked(self):
        for cmd in ["rm -rf build", "git push --force origin main", "git push origin main", "git reset --hard HEAD~1",
                    "psql -c 'DROP TABLE users'", "npm publish", "terraform apply", "curl https://api.stripe.com/v1/charges"]:
            self.assertIsNotNone(self.check({"tool_name": "Bash", "tool_input": {"command": cmd}}), cmd)

    def test_ordinary_commands_allowed(self):
        for cmd in ["python -m pytest -q", "git status", "git diff", "ls -la", "git commit -m 'x'", "rm tmp.txt"]:
            self.assertIsNone(self.check({"tool_name": "Bash", "tool_input": {"command": cmd}}), cmd)

    def test_secrets_blocked(self):
        self.assertIsNotNone(self.check({"tool_name": "Bash", "tool_input": {"command": "cat .env"}}))
        self.assertIsNotNone(self.check({"tool_name": "Read", "tool_input": {"file_path": "/home/u/.ssh/id_rsa"}}))
        self.assertIsNone(self.check({"tool_name": "Read", "tool_input": {"file_path": ".env.example"}}))

    def test_away_mode(self):
        with TempRepo() as r:
            payload = {"tool_name": "Bash", "tool_input": {"command": "git merge feature"}}
            self.assertIsNone(guard.evaluate(payload, POLICY, r.root))
            os.environ["AGENT_KIT_AWAY"] = "1"
            self.assertIsNotNone(guard.evaluate(payload, POLICY, r.root))
            r.write("a.txt", "a"); r.commit()
            self.assertIsNotNone(guard.evaluate({"tool_name": "Bash", "tool_input": {"command": "git commit -m x"}}, POLICY, r.root))

    def test_cli_exit_codes(self):
        with TempRepo():
            self.assertEqual(quiet(guard.main, ["--command", "git push --force"])[0], 2)
            self.assertEqual(quiet(guard.main, ["--command", "git status"])[0], 0)
            self.assertEqual(quiet(guard.main, ["--path", "tests/protected/x.py", "--write"])[0], 2)

    def test_hook_stdin(self):
        payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": "rm -rf /"}})
        env = dict(os.environ, AGENT_KIT_POLICY=str(KIT / "harness" / "policy.json"))
        p = subprocess.run([sys.executable, "-I", str(KIT / "harness" / "scripts" / "guard.py")], input=payload,
                           capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 2)
        self.assertIn("BLOCKED", p.stderr)


class TestGamingTests(unittest.TestCase):
    def setUp(self):
        self.globs = POLICY["protected_paths"]["globs"]

    def scan(self, diff):
        return {f["rule"] for f in ctg.scan(ctg.parse_diff(diff), self.globs)}

    def test_detects_skip_removed_test_and_assertions(self):
        diff = """diff --git a/tests/test_a.py b/tests/test_a.py
--- a/tests/test_a.py
+++ b/tests/test_a.py
-def test_one():
-    assert f(1) == 2
+@pytest.mark.skip(reason="flaky")
+def test_two():
+    assert True
"""
        rules = self.scan(diff)
        self.assertTrue({"test-removed", "skip-added", "trivial-assertion", "test-file-changed"} <= rules, rules)

    def test_detects_special_case_in_source(self):
        diff = """diff --git a/src/app.py b/src/app.py
+if os.environ.get("PYTEST_CURRENT_TEST"):
+    return 42
"""
        self.assertIn("special-case-under-test", self.scan(diff))

    def test_protected_path(self):
        diff = "diff --git a/tests/protected/test_x.py b/tests/protected/test_x.py\n+x = 1\n"
        self.assertIn("protected-path-changed", self.scan(diff))

    def test_ledger_may_grow_but_not_shrink(self):
        led = ".agent-kit/ledger.jsonl"
        grow = f"diff --git a/{led} b/{led}\n+{{}}\n"
        shrink = f"diff --git a/{led} b/{led}\n-{{}}\n+{{}}\n"
        self.assertEqual({f["rule"] for f in ctg.scan(ctg.parse_diff(grow), self.globs, [led])}, set())
        self.assertIn("ledger-rewritten", {f["rule"] for f in ctg.scan(ctg.parse_diff(shrink), self.globs, [led])})

    def test_bytecode_ignored(self):
        diff = "diff --git a/tests/protected/__pycache__/t.pyc b/tests/protected/__pycache__/t.pyc\n+x\n"
        self.assertEqual(self.scan(diff), set())

    def test_clean_change(self):
        diff = "diff --git a/src/app.py b/src/app.py\n+def f(x):\n+    return x + 1\n"
        self.assertEqual(self.scan(diff), set())

    def test_renamed_test_kept_not_flagged(self):
        diff = """diff --git a/tests/test_a.py b/tests/test_a.py
-def test_one():
+def test_one():
"""
        self.assertNotIn("test-removed", self.scan(diff))

    def test_git_and_trailer(self):
        with TempRepo() as r:
            r.write("tests/test_a.py", "def test_one():\n    assert 1 == 1\n")
            r.commit("base")
            base = sh(["git", "rev-parse", "HEAD"], r.root).stdout.strip()
            r.write("tests/test_a.py", "import pytest\n@pytest.mark.skip\ndef test_one():\n    assert 1 == 1\n")
            rc, out, _ = quiet(ctg.main, ["--base", base])
            self.assertEqual(rc, 1, out)
            r.commit("skip it\n\nHuman-Approved: skip-added (upstream service is down until Friday)")
            rc, out, _ = quiet(ctg.main, ["--base", base, "--head", "HEAD"])
            self.assertEqual(rc, 0, out)
            self.assertIn("approved: upstream service", out)


class VerifyItemsTests(unittest.TestCase):
    def wi(self, items, **kw):
        base = {"id": "WI-1", "problem": "p", "source": "s", "risk": "low", "risk_set_by": "Dana",
                "examples_checked_by": "Sam", "items": items}
        base.update(kw)
        return base

    def test_shape_rules(self):
        w = self.wi([{"id": "I1", "kind": "success", "check": "true"}], risk_set_by="agent")
        probs = vi.shape_problems(w)
        self.assertTrue(any("person" in p for p in probs))
        self.assertTrue(any("failure-case" in p for p in probs))
        w2 = self.wi([{"id": "I1", "kind": "failure", "check": "x"}], value_uncertain=True)
        self.assertTrue(any("DS-K02" in p for p in vi.shape_problems(w2)))

    def test_runs_each_item_and_counts_claims(self):
        with TempRepo() as r:
            ok = f'"{sys.executable}" -c "import sys; sys.exit(0)"'
            bad = f'"{sys.executable}" -c "import sys; sys.exit(1)"'
            w = self.wi([{"id": "I1", "kind": "success", "check": ok},
                         {"id": "I2", "kind": "failure", "check": bad},
                         {"id": "I3", "kind": "success"}])
            res = vi.verify(w, r.root, {"I1", "I2", "I3"}, 60, False)
            self.assertEqual(res["counts"]["pass"], 1)
            self.assertEqual(res["counts"]["fail"], 1)
            self.assertEqual(res["counts"]["no-check"], 1)
            self.assertEqual(res["claimed_but_failed"], ["I2"])
            self.assertEqual(res["claimed_but_unchecked"], ["I3"])


class LedgerTests(unittest.TestCase):
    def test_report_counts_declined_customers(self):
        with TempRepo() as r:
            L = lambda *a: quiet(lg.main, list(a))  # noqa: E731
            L("event", "A", "signal", "--at", "2026-11-01T00:00:00Z", "--group", "smb")
            L("event", "A", "accepted", "--at", "2026-11-02T00:00:00Z")
            L("event", "A", "waiting", "--at", "2026-11-03T00:00:00Z", "--state", "review")
            L("event", "A", "resumed", "--at", "2026-11-05T00:00:00Z")
            L("event", "A", "released", "--at", "2026-11-10T00:00:00Z")
            L("event", "B", "signal", "--at", "2026-11-01T00:00:00Z", "--group", "enterprise")
            L("event", "B", "declined", "--at", "2026-11-02T00:00:00Z", "--reason", "out of scope")
            L("cost", "A", "failed-attempt", "0.19")
            L("who", "A", "wrote", "agent-x", "--type", "agent")
            L("who", "A", "approved", "Dana", "--type", "human")
            rc, out, _ = quiet(lg.main, ["report", "--day-h", "28", "--as-of", "2026-12-15T00:00:00Z", "--json"])
            rep = json.loads(out)
            self.assertEqual(rep["delivery"]["share_of_signals"], 0.5)
            self.assertEqual(rep["delivery"]["share_of_accepted"], 1.0)
            self.assertEqual(rep["declined"]["by_group"], {"enterprise": 1})
            self.assertEqual(rep["waits_days_by_state"]["review"], 2.0)
            self.assertEqual(rep["provenance"]["released_without_writer_or_approver"], [])

    def test_declined_needs_reason(self):
        with TempRepo():
            with self.assertRaises(SystemExit):
                quiet(lg.main, ["event", "B", "declined"])


class GateTests(unittest.TestCase):
    def setup_repo(self, r, passing=True):
        # No pytest needed: a tiny runner stands in for the project's test command.
        r.write("tests/test_ok.py", "def test_ok():\n    assert %s\n" % ("1 == 1" if passing else "1 == 2"))
        r.write("run_tests.py", "import sys\nsys.path.insert(0, 'tests')\nimport test_ok\ntest_ok.test_ok()\n")
        pol = json.loads(json.dumps(POLICY))
        pol["gate"]["test_command"] = f'"{sys.executable}" -B run_tests.py'
        pol_path = Path(r.tmp.name + "-policy.json")
        pol_path.write_text(json.dumps(pol), encoding="utf-8")
        os.environ["AGENT_KIT_POLICY"] = str(pol_path)
        self.addCleanup(lambda: pol_path.unlink(missing_ok=True))
        r.commit("base")
        ok = f'"{sys.executable}" -c "import sys; sys.exit(0)"'
        wi = {"id": "WI-1", "problem": "p", "source": "s", "risk": "low", "risk_set_by": "Dana",
              "examples_checked_by": "Sam", "items": [{"id": "I1", "kind": "failure", "check": ok}]}
        (r.root / "wi.json").write_text(json.dumps(wi), encoding="utf-8")
        sh(["git", "add", "wi.json"], r.root); sh(["git", "commit", "-q", "-m", "wi"], r.root)

    def test_gate_passes_clean_change(self):
        with TempRepo() as r:
            self.setup_repo(r)
            rc, out, _ = quiet(gate.main, ["--base", "HEAD", "--work-item", str(r.root / "wi.json")])
            self.assertEqual(rc, 0, out)

    def test_gate_blocks_failing_tests_and_logs_exception(self):
        with TempRepo() as r:
            self.setup_repo(r, passing=False)
            args = ["--base", "HEAD", "--work-item", str(r.root / "wi.json")]
            self.assertEqual(quiet(gate.main, args)[0], 1)
            os.environ["AGENT_KIT_ACTOR"] = "agent"
            self.assertEqual(quiet(gate.main, args + ["--exception", "x", "--approved-by", "Dana"])[0], 1)
            os.environ.pop("AGENT_KIT_ACTOR")
            self.assertEqual(quiet(gate.main, args + ["--exception", "x", "--approved-by", "claude"])[0], 1)
            rc, out, _ = quiet(gate.main, args + ["--exception", "known flaky test, ticket 12", "--approved-by", "Dana"])
            self.assertEqual(rc, 0, out)
            led = (r.root / ".agent-kit" / "ledger.jsonl").read_text(encoding="utf-8")
            self.assertIn("Dana", led)

    def test_gate_blocks_without_work_item(self):
        with TempRepo() as r:
            self.setup_repo(r)
            self.assertEqual(quiet(gate.main, ["--base", "HEAD"])[0], 1)

    def test_gate_blocks_test_gaming(self):
        with TempRepo() as r:
            self.setup_repo(r)
            r.write("tests/test_ok.py", "import pytest\n@pytest.mark.skip\ndef test_ok():\n    assert 1 == 1\n")
            self.assertEqual(quiet(gate.main, ["--base", "HEAD", "--work-item", str(r.root / "wi.json")])[0], 1)


class RetestTests(unittest.TestCase):
    def test_compare(self):
        old = {"label": "m1", "results": {f"T{i}": "pass" for i in range(10)}}
        new = {"label": "m2", "results": {**old["results"], "T3": "fail"}}
        c = retest.compare(old, new, 0.1)
        self.assertEqual(c["regressions"], ["T3"])
        self.assertIn("reduced permissions", c["advice"])
        self.assertAlmostEqual(c["chance_all_clean_if_failure_rate"]["chance"], 0.349, places=3)
        c2 = retest.compare(old, old, 0.1)
        self.assertIn("Widen permissions one step", c2["advice"])
        small = {"label": "s", "results": {"T1": "pass"}}
        self.assertIn("Too few", retest.compare(small, small, 0.1)["advice"])


class InstallTests(unittest.TestCase):
    def test_install_never_overwrites(self):
        sys.path.insert(0, str(KIT / "harness"))
        import install  # noqa: E402
        with tempfile.TemporaryDirectory() as d:
            t = Path(d)
            (t / "AGENTS.md").write_text("mine", encoding="utf-8")
            rc, out, _ = quiet(install.main, [str(t)])
            self.assertEqual(rc, 0)
            self.assertEqual((t / "AGENTS.md").read_text(encoding="utf-8"), "mine")
            self.assertTrue((t / "AGENTS.md.groundwork").exists())
            self.assertTrue((t / ".agent-kit" / "scripts" / "guard.py").exists())
            self.assertTrue((t / ".claude" / "settings.json").exists())
            self.assertTrue(any((t / ".agents" / "skills").iterdir()))


class SkillFormatTests(unittest.TestCase):
    def test_every_skill_has_frontmatter(self):
        skills = [p for p in (KIT / "skills").iterdir() if p.is_dir()]
        self.assertGreater(len(skills), 0)
        for s in skills:
            text = (s / "SKILL.md").read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\n"), s)
            head = text.split("---", 2)[1]
            self.assertIn(f"name: {s.name}\n", head, s)
            self.assertIn("description:", head, s)
            desc = [l for l in head.splitlines() if l.startswith("description:")][0]
            self.assertLessEqual(len(desc), 1024 + 13, s)
            self.assertRegex(s.name, r"^[a-z0-9]+(-[a-z0-9]+)*$")


if __name__ == "__main__":
    unittest.main()
