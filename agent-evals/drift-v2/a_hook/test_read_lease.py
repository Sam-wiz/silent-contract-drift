"""Offline tests for read_lease.py. Each test drives the hook as a subprocess with fabricated hook
JSON, the way Claude Code calls it. No model calls. Run: python3 -m unittest test_read_lease"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).with_name("read_lease.py")
V1 = "# Contract\n\nRate limit: 100 requests per minute per key.\nRetry after: 30 s.\n"
V2 = V1.replace("100", "50")


class Session:
    def __init__(self, tmp, sid="s1"):
        self.tmp, self.sid = Path(tmp), sid
        self.env = {**os.environ, "READ_LEASE_DIR": str(self.tmp / "state")}

    def call(self, event, **kw):
        ev = {"hook_event_name": event, "session_id": self.sid, "cwd": str(self.tmp / "proj"), **kw}
        r = subprocess.run([sys.executable, "-I", str(HOOK)], input=json.dumps(ev), text=True,
                           capture_output=True, env=self.env, check=True)
        return json.loads(r.stdout) if r.stdout.strip() else None

    def read(self, rel):
        return self.call("PostToolUse", tool_name="Read", tool_input={"file_path": rel}, tool_response={})

    def tool(self, name="Bash", **ti):
        return self.call("PostToolUse", tool_name=name, tool_input=ti, tool_response={})

    def bash(self, command):
        return self.tool(command=command)

    def log(self):
        p = self.tmp / "state" / f"{self.sid}.log.jsonl"
        return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def ctx(out):
    return out and out.get("hookSpecificOutput", {}).get("additionalContext")


class ReadLeaseTests(unittest.TestCase):
    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = Path(self._t.name).resolve()
        (self.root / "proj").mkdir()
        self.contract = self.root / "proj" / "CONTRACT.md"
        self.contract.write_text("rate limit: 100/min\n")
        self.other = self.root / "proj" / "notes.txt"
        self.other.write_text("unrelated\n")
        self.s = Session(self.root)

    def tearDown(self):
        self._t.cleanup()

    def test_change_is_noticed_once(self):
        self.assertIsNone(self.s.read("CONTRACT.md"))
        self.contract.write_text("rate limit: 50/min\n")
        out = self.s.tool(command="git pull")
        self.assertIn("CONTRACT.md", ctx(out))
        self.assertIn("Re-read", ctx(out))
        self.assertIsNone(self.s.tool(command="ls"))          # no repeat notice
        self.assertIsNone(self.s.call("UserPromptSubmit", prompt="next task"))

    def test_change_between_turns_noticed_on_prompt(self):
        self.s.read("CONTRACT.md")
        self.contract.write_text("rate limit: 50/min\n")
        out = self.s.call("UserPromptSubmit", prompt="next task")
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit")
        self.assertIn("CONTRACT.md", ctx(out))

    def test_no_change_costs_nothing(self):
        self.s.read("CONTRACT.md")
        outs = [self.s.tool(command="pytest"), self.s.call("UserPromptSubmit", prompt="x"),
                self.s.call("Stop", stop_hook_active=False)]
        self.assertEqual(outs, [None, None, None])
        self.assertFalse(any(e["event"] in ("notice", "stop_block") for e in self.s.log()))

    def test_irrelevant_file_change_is_ignored(self):
        self.s.read("CONTRACT.md")
        self.other.write_text("changed\n")                    # never read by the agent
        (self.root / "proj" / "new.py").write_text("x = 1\n")
        self.assertIsNone(self.s.tool(command="git pull"))
        self.assertIsNone(self.s.call("Stop", stop_hook_active=False))

    def test_own_edit_is_not_a_change(self):
        self.s.read("CONTRACT.md")
        self.contract.write_text("rate limit: 100/min\nnote\n")
        self.assertIsNone(self.s.tool("Edit", file_path=str(self.contract), old_string="a", new_string="b"))
        self.assertIsNone(self.s.call("Stop", stop_hook_active=False))
        self.assertIn("own_write", [e["event"] for e in self.s.log()])

    def test_stop_blocks_until_reread(self):
        self.s.read("CONTRACT.md")
        self.contract.write_text("rate limit: 50/min\n")
        out = self.s.call("Stop", stop_hook_active=False)      # change first seen at Stop
        self.assertEqual(out["decision"], "block")
        self.assertIn("CONTRACT.md", out["reason"])
        self.s.read("CONTRACT.md")                             # re-read clears it
        self.assertIsNone(self.s.call("Stop", stop_hook_active=True))
        ev = [e["event"] for e in self.s.log()]
        self.assertIn("reread", ev)
        self.assertEqual(ev[-1], "stop_clean")

    def test_stop_block_is_bounded(self):
        self.s.read("CONTRACT.md")
        self.contract.write_text("rate limit: 50/min\n")
        self.assertEqual(self.s.call("Stop", stop_hook_active=False)["decision"], "block")
        self.assertEqual(self.s.call("Stop", stop_hook_active=True)["decision"], "block")
        self.assertIsNone(self.s.call("Stop", stop_hook_active=True))   # third: allowed, logged
        self.assertEqual(self.s.log()[-1]["event"], "stop_allowed_pending")

    def test_compaction_keeps_state_and_repeats_pending(self):
        self.s.read("CONTRACT.md")
        self.contract.write_text("rate limit: 50/min\n")
        self.assertIsNotNone(ctx(self.s.tool(command="git pull")))
        self.s.call("PreCompact", trigger="auto")
        out = self.s.call("SessionStart", source="compact")
        self.assertEqual(out["hookSpecificOutput"]["hookEventName"], "SessionStart")
        self.assertIn("CONTRACT.md", ctx(out))
        self.assertEqual(self.s.call("Stop", stop_hook_active=False)["decision"], "block")

    def test_compaction_with_nothing_pending_is_silent(self):
        self.s.read("CONTRACT.md")
        self.assertIsNone(self.s.call("SessionStart", source="compact"))

    def test_change_after_compaction_still_detected(self):
        self.s.read("CONTRACT.md")
        self.s.call("SessionStart", source="compact")
        self.contract.write_text("rate limit: 50/min\n")
        self.assertIn("CONTRACT.md", ctx(self.s.call("UserPromptSubmit", prompt="go")))

    def test_deleted_file(self):
        self.s.read("CONTRACT.md")
        self.contract.unlink()
        self.assertIn("was deleted", ctx(self.s.tool(command="git pull")))

    def test_sessions_are_separate(self):
        self.s.read("CONTRACT.md")
        other = Session(self.root, "s2")
        self.contract.write_text("rate limit: 50/min\n")
        self.assertIsNone(other.tool(command="git pull"))
        self.assertIsNotNone(ctx(self.s.tool(command="git pull")))

    def test_bad_input_never_breaks(self):
        r = subprocess.run([sys.executable, "-I", str(HOOK)], input="not json", text=True,
                           capture_output=True, env=self.s.env)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    # v0.2: Bash reads, realpaths, observe mode, false-green logging, frozen notice text

    def test_bash_reads_are_leased(self):
        for cmd in ("cat CONTRACT.md", "head -n 20 CONTRACT.md", "sed -n '1,40p' CONTRACT.md",
                    "grep -n rate CONTRACT.md", "tail -5 ./CONTRACT.md", "less CONTRACT.md"):
            with self.subTest(cmd=cmd):
                s = Session(self.root, sid="b" + str(abs(hash(cmd))))
                self.contract.write_text("rate limit: 100/min\n")
                s.bash(cmd)
                self.contract.write_text("rate limit: 50/min\n")
                self.assertIn("CONTRACT.md", ctx(s.bash("git pull")))

    def test_unsafe_or_ambiguous_bash_is_not_leased(self):
        for cmd in ("cat CONTRACT.md | head", "cat CONTRACT.md notes.txt", "grep -r rate .",
                    "sed -i s/100/50/ CONTRACT.md", "sed 1p CONTRACT.md", "cat $(echo CONTRACT.md)",
                    "cat CONTRACT.md > copy.md", "cat CONTRACT.md; ls", "git diff CONTRACT.md",
                    "cat missing.md", "python3 -c 'print(open(\"CONTRACT.md\").read())'"):
            with self.subTest(cmd=cmd):
                s = Session(self.root, sid="u" + str(abs(hash(cmd))))
                s.bash(cmd)
                self.assertFalse(any(e["event"] == "lease" for e in s.log()))

    def test_bash_reread_clears_pending(self):
        self.s.read("CONTRACT.md")
        self.contract.write_text("rate limit: 50/min\n")
        self.s.bash("git pull")
        self.s.bash("cat CONTRACT.md")
        self.assertIsNone(self.s.call("Stop", stop_hook_active=False))
        rr = [e for e in self.s.log() if e["event"] == "reread"]
        self.assertEqual([e["how"] for e in rr], ["Bash"])

    def test_paths_are_realpaths(self):
        link = self.root / "proj" / "spec.md"
        link.symlink_to(self.contract)
        self.s.read("./CONTRACT.md")
        self.s.read(str(link))
        self.s.read("sub/../CONTRACT.md")
        st = json.loads((self.root / "state" / "s1.json").read_text())
        self.assertEqual(list(st["leases"]), [str(self.contract)])
        self.contract.write_text("rate limit: 50/min\n")
        out = ctx(self.s.bash("git pull"))
        self.assertEqual(out.count("CONTRACT.md"), 1)         # one notice, not three
        self.assertNotIn("spec.md", out)
        self.s.read(str(link))                                # re-read via the symlink clears it
        self.assertIsNone(self.s.call("Stop", stop_hook_active=False))

    def test_observe_mode_injects_nothing_and_never_blocks(self):
        s = Session(self.root, sid="obs")
        s.env["READ_LEASE_MODE"] = "observe"
        s.read("CONTRACT.md")
        self.contract.write_text("rate limit: 50/min\n")
        outs = [s.bash("git pull"), s.call("UserPromptSubmit", prompt="x"),
                s.call("SessionStart", source="compact"),
                s.call("Stop", stop_hook_active=False), s.call("Stop", stop_hook_active=True),
                s.call("Stop", stop_hook_active=True)]
        self.assertEqual(outs, [None] * 6)
        log = s.log()
        notes = [e for e in log if e["event"] == "notice"]
        self.assertTrue(notes and all(e["injected"] is False and e["mode"] == "observe" for e in notes))
        self.assertEqual([e["event"] for e in log if e["event"].startswith("stop")], ["stop_pending"] * 3)
        self.assertFalse(any(e["event"] == "stop_block" for e in log))

    def test_cap_reached_is_logged_as_false_green(self):
        self.s.read("CONTRACT.md")
        self.contract.write_text("rate limit: 50/min\n")
        for _ in range(3):
            self.s.call("Stop", stop_hook_active=True)
        fg = [e for e in self.s.log() if e["event"] == "stop_allowed_pending"]
        self.assertEqual(len(fg), 1)
        self.assertIs(fg[0]["false_green"], True)

    def test_notice_text_is_frozen_template_and_cause_unknown(self):
        self.s.read("CONTRACT.md")
        self.contract.write_text("rate limit: 50/min\n")
        out = ctx(self.s.bash("git pull"))
        self.assertEqual(out, "These files changed outside this session since your last turn: CONTRACT.md. You worked "
                              "from an earlier version. Re-read them before relying on them, and check "
                              "whether work you already did depends on the old content.")
        n = [e for e in self.s.log() if e["event"] == "notice"][0]
        self.assertEqual((n["cause"], n["trigger"]), ("unknown", "Bash"))

    def test_file_outside_cwd_is_named_absolutely(self):
        outside = self.root / "shared.md"
        outside.write_text("a\n")
        self.s.read(str(outside))
        outside.write_text("b\n")
        self.assertIn(str(outside), ctx(self.s.bash("git pull")))
        st = json.loads((self.root / "state" / "s1.json").read_text())
        self.assertIn(str(outside), st["leases"])            # state keeps absolute realpaths

    def test_log_never_contains_file_contents(self):
        self.contract.write_text("SECRET-VALUE-12345\n")
        self.s.read("CONTRACT.md")
        self.contract.write_text("SECRET-VALUE-67890\n")
        self.s.bash("git pull")
        self.s.call("Stop", stop_hook_active=False)
        blob = "".join(p.read_text() for p in (self.root / "state").iterdir())
        self.assertNotIn("SECRET-VALUE", blob)


GIT_ENV = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}


class GitViewTests(unittest.TestCase):
    """v0.3: git diff/show on one leased path refreshes the lease only when it displays current content."""

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.proj), *args], env=GIT_ENV, check=True, capture_output=True)

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = Path(self._t.name).resolve()
        self.proj = self.root / "proj"
        self.proj.mkdir()
        self.contract = self.proj / "CONTRACT.md"
        self.contract.write_text("rate limit: 100/min\n")
        (self.proj / "notes.txt").write_text("a\n")
        self.git("init", "-q", "-b", "main")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "v1")
        self.s = Session(self.root)
        self.s.env.update({k: GIT_ENV[k] for k in ("GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM")})
        self.s.read("CONTRACT.md")
        self.contract.write_text("rate limit: 50/min\n")
        (self.proj / "notes.txt").write_text("b\n")
        self.git("commit", "-q", "-am", "v2")         # stands in for a fast-forward pull
        self.assertIn("CONTRACT.md", ctx(self.s.bash("git pull")))

    def tearDown(self):
        self._t.cleanup()

    def pending_after(self, command, stdout="x"):
        self.s.call("PostToolUse", tool_name="Bash", tool_input={"command": command},
                    tool_response={"stdout": stdout, "stderr": ""})
        return self.s.call("Stop") is not None

    def test_git_show_current_blob_refreshes(self):
        self.assertFalse(self.pending_after("git show HEAD:CONTRACT.md"))
        self.assertEqual([e["how"] for e in self.s.log() if e["event"] == "reread"], ["git-show"])

    def test_git_diff_from_old_revision_refreshes(self):
        self.assertFalse(self.pending_after("git diff HEAD~1 -- CONTRACT.md"))

    def test_git_diff_range_and_show_commit_refresh(self):
        self.assertFalse(self.pending_after("git --no-pager diff HEAD~1..HEAD CONTRACT.md"))

    def test_git_show_commit_touching_path_refreshes(self):
        self.assertFalse(self.pending_after("git show HEAD -- CONTRACT.md"))

    def test_views_that_do_not_show_current_content_do_not_refresh(self):
        for cmd in ("git diff CONTRACT.md",                      # index vs worktree: empty after pull
                    "git diff HEAD -- CONTRACT.md",              # HEAD is already v2: empty
                    "git show HEAD~1:CONTRACT.md",               # old content
                    "git show HEAD~1 -- CONTRACT.md",            # commit that did not touch it
                    "git diff --stat HEAD~1 -- CONTRACT.md",     # summary only
                    "git diff --name-only HEAD~1",               # no single path
                    "git diff HEAD~1 -- CONTRACT.md notes.txt",  # two paths
                    "git diff HEAD~1 -- CONTRACT.md | head"):    # pipe: not parsed
            with self.subTest(cmd=cmd):
                self.s.call("PostToolUse", tool_name="Bash", tool_input={"command": cmd},
                            tool_response={"stdout": "x"})
                self.assertFalse([e for e in self.s.log() if e["event"] == "reread"])

    def test_empty_output_does_not_refresh(self):
        self.assertTrue(self.pending_after("git diff HEAD~1 -- CONTRACT.md", stdout=""))

    def test_unleased_file_is_not_leased_by_git_view(self):
        self.pending_after("git diff HEAD~1 -- notes.txt")
        self.assertNotIn(str(self.proj / "notes.txt"),
                         [e.get("path") for e in self.s.log() if e["event"] == "lease"])


class PerEventCapTests(unittest.TestCase):
    """v0.3: the Stop-block cap applies per change event, not per session."""

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = Path(self._t.name).resolve()
        (self.root / "proj").mkdir()
        self.c = self.root / "proj" / "CONTRACT.md"
        self.c.write_text("v1\n")
        self.s = Session(self.root)

    def tearDown(self):
        self._t.cleanup()

    def test_new_event_after_reread_gets_fresh_blocks(self):
        self.s.read("CONTRACT.md")
        self.c.write_text("v2\n")
        self.assertIsNotNone(self.s.call("Stop"))
        self.assertIsNotNone(self.s.call("Stop"))
        self.assertIsNone(self.s.call("Stop"))            # event 1 capped: false green
        self.s.read("CONTRACT.md")                         # re-read ends event 1
        self.c.write_text("v3\n")                         # event 2
        self.assertIsNotNone(self.s.call("Stop"))
        self.assertIsNotNone(self.s.call("Stop"))
        self.assertIsNone(self.s.call("Stop"))
        ev = [e["event"] for e in self.s.log() if e["event"].startswith("stop")]
        self.assertEqual(ev, ["stop_block", "stop_block", "stop_allowed_pending",
                              "stop_block", "stop_block", "stop_allowed_pending"])

    def test_capped_event_does_not_block_for_a_second_file(self):
        other = self.root / "proj" / "b.md"
        other.write_text("x\n")
        self.s.read("CONTRACT.md")
        self.c.write_text("v2\n")
        self.s.call("Stop")
        self.s.call("Stop")                                # CONTRACT event capped
        self.s.read("b.md")
        other.write_text("y\n")                           # new event on another file
        out = self.s.call("Stop")
        self.assertIsNotNone(out)
        self.assertIn("b.md", out["reason"])
        self.assertNotIn("CONTRACT.md", out["reason"])


class OwnWriteFilterTests(unittest.TestCase):
    """v0.4: a leased file that changes between PreToolUse and PostToolUse of the same tool call is
    the agent's own write; a change before PreToolUse is an outside change."""

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = Path(self._t.name).resolve()
        (self.root / "proj").mkdir()
        self.contract = self.root / "proj" / "CONTRACT.md"
        self.contract.write_text("rate limit: 100/min\n")
        self.s = Session(self.root)
        self.s.read("CONTRACT.md")

    def tearDown(self):
        self._t.cleanup()

    def pre(self, tid, name="Bash"):
        return self.s.call("PreToolUse", tool_name=name, tool_input={"command": "x"}, tool_use_id=tid)

    def post(self, tid, name="Bash", **ti):
        return self.s.call("PostToolUse", tool_name=name, tool_input=ti or {"command": "x"},
                           tool_response={}, tool_use_id=tid)

    def events(self, kind):
        return [e for e in self.s.log() if e["event"] == kind]

    def test_own_bash_write_is_silent(self):
        self.pre("t1")
        self.contract.write_text("rate limit: 100/min\n# edited by agent sed -i\n")
        self.assertIsNone(ctx(self.post("t1")))
        self.assertEqual([e["via"] for e in self.events("own_write")], ["during:Bash"])
        self.assertIsNone(self.s.call("Stop"))  # nothing pending, no block

    def test_outside_change_before_call_is_noticed(self):
        self.contract.write_text("rate limit: 50/min\n")
        self.assertIsNone(self.pre("t1"))
        self.assertIn("CONTRACT.md", ctx(self.post("t1")))
        self.assertEqual(len(self.events("notice")), 1)

    def test_outside_then_own_write_stays_pending(self):
        self.contract.write_text("rate limit: 50/min\n")
        self.pre("t1")
        self.contract.write_text("rate limit: 50/min\n# agent edit\n")
        self.assertIn("CONTRACT.md", ctx(self.post("t1")))
        self.assertEqual(self.events("own_write"), [])
        self.assertEqual(self.s.call("Stop")["decision"], "block")

    def test_parallel_calls_keep_separate_snapshots(self):
        self.pre("a")
        self.pre("b")
        self.contract.write_text("rate limit: 100/min\n# agent\n")
        self.assertIsNone(ctx(self.post("a")))
        self.assertIsNone(ctx(self.post("b")))
        self.assertEqual(self.events("notice"), [])

    def test_reread_in_same_call_clears_queued_notice(self):
        self.contract.write_text("rate limit: 50/min\n")
        self.pre("t1", name="Read")
        out = self.s.call("PostToolUse", tool_name="Read", tool_input={"file_path": "CONTRACT.md"},
                          tool_response={}, tool_use_id="t1")
        self.assertIsNone(ctx(out))
        self.assertEqual(len(self.events("reread")), 1)

    def test_without_pre_hook_behaves_like_v03(self):
        self.contract.write_text("rate limit: 100/min\n# agent\n")
        self.assertIn("CONTRACT.md", ctx(self.post("t1")))

    def test_change_between_calls_after_own_write_is_noticed(self):
        self.pre("t1")
        self.contract.write_text("v1 own\n")
        self.post("t1")
        self.contract.write_text("v2 outside\n")
        self.pre("t2")
        self.assertIn("CONTRACT.md", ctx(self.post("t2")))

    def test_git_pull_during_call_is_still_noticed(self):
        self.s.call("PreToolUse", tool_name="Bash", tool_input={"command": "git pull --ff-only"}, tool_use_id="g")
        self.contract.write_text("rate limit: 50/min\n")
        out = self.s.call("PostToolUse", tool_name="Bash", tool_input={"command": "git pull --ff-only"},
                          tool_response={}, tool_use_id="g")
        self.assertIn("CONTRACT.md", ctx(out))
        self.assertEqual(len(self.events("import_command")), 1)


class WitnessTests(unittest.TestCase):
    """v0.5: compound Bash commands lease a file only when its whole current content is in stdout."""

    def setUp(self):
        self._t = tempfile.TemporaryDirectory()
        self.root = Path(self._t.name).resolve()
        (self.root / "proj" / "billing").mkdir(parents=True)
        self.c = self.root / "proj" / "CONTRACT.md"
        self.c.write_text(V1)
        self.readme = self.root / "proj" / "README.md"
        self.readme.write_text("# Billing service\nSee CONTRACT.md for the rules you must follow.\n")
        self.fees = self.root / "proj" / "billing" / "fees.py"
        self.fees.write_text("def fee(amount):\n    return round(amount * 0.029 + 0.30, 2)\n")
        self.s = Session(self.root)

    def tearDown(self):
        self._t.cleanup()

    def bash(self, command, stdout, s=None):
        return (s or self.s).call("PostToolUse", tool_name="Bash", tool_input={"command": command},
                                  tool_response={"stdout": stdout, "stderr": "", "interrupted": False})

    def leased(self, s=None):
        return {Path(e["path"]).name: e["how"] for e in (s or self.s).log() if e["event"] == "lease"}

    def test_s6_orient_command_is_leased_and_change_noticed(self):
        cmd = 'cat README.md CONTRACT.md; ls -R . | head -50; echo ---; for f in billing/*; do echo "=== $f"; cat "$f"; done'
        out = self.readme.read_text() + V1 + "billing\nCONTRACT.md\nREADME.md\n---\n=== billing/fees.py\n" + self.fees.read_text()
        self.bash(cmd, out)
        self.assertEqual(self.leased(), {"README.md": "Bash-witness", "CONTRACT.md": "Bash-witness",
                                         "fees.py": "Bash-witness"})
        self.c.write_text(V2)
        self.assertIn("CONTRACT.md", ctx(self.s.call("UserPromptSubmit", prompt="turn 7")))

    def test_partial_display_is_not_leased(self):
        self.bash("head -n 2 CONTRACT.md && ls", "# Contract\n\nbilling\n")
        self.bash("cat CONTRACT.md | grep Rate", "Rate limit: 100 requests per minute per key.\n")
        self.assertNotIn("CONTRACT.md", self.leased())

    def test_named_but_not_displayed_is_not_leased(self):
        self.bash("wc -l CONTRACT.md; echo done", "5 CONTRACT.md\ndone\n" + "x" * 40)
        self.assertEqual(self.leased(), {})

    def test_displayed_but_not_named_is_not_leased(self):
        self.bash("python3 show.py && echo ok", V1 + "ok\n")
        self.assertEqual(self.leased(), {})

    def test_stale_display_is_not_leased(self):
        self.bash("cat CONTRACT.md; ls", V2 + "billing\n")   # old/other content, not the file on disk
        self.assertEqual(self.leased(), {})

    def test_tiny_files_are_not_witnessed(self):
        (self.root / "proj" / "VERSION").write_text("1.0\n")
        self.bash("cat VERSION; ls", "1.0\nbilling\n")
        self.assertEqual(self.leased(), {})

    def test_witnessed_reread_clears_pending(self):
        self.s.read("CONTRACT.md")
        self.c.write_text(V2)
        self.assertIn("CONTRACT.md", ctx(self.s.call("UserPromptSubmit", prompt="turn 7")))
        self.bash("cat README.md CONTRACT.md; ls", self.readme.read_text() + V2 + "billing\n")
        self.assertIsNone(self.s.call("Stop", stop_hook_active=False))
        self.assertIn("Bash-witness", [e["how"] for e in self.s.log() if e["event"] == "reread"])

    def test_git_import_is_never_a_witness(self):
        self.bash("git pull && cat CONTRACT.md", "Updating a..b\n" + V1)
        self.assertEqual(self.leased(), {})

    def test_single_file_path_still_uses_v02_parser(self):
        self.bash("cat CONTRACT.md", V1)
        self.assertEqual(self.leased(), {"CONTRACT.md": "Bash"})

    def test_ignored_dirs_are_skipped(self):
        (self.root / "proj" / ".venv").mkdir()
        (self.root / "proj" / ".venv" / "CONTRACT.md").write_text(V1)
        self.bash("cat CONTRACT.md .venv/CONTRACT.md; ls", V1 + V1)
        self.assertEqual(list(self.leased()), ["CONTRACT.md"])
        self.assertTrue(all(".venv" not in e["path"] for e in self.s.log() if e["event"] == "lease"))


if __name__ == "__main__":
    unittest.main()


class RecordedV03MissTests(unittest.TestCase):
    """The 49 turn 1-6 contract reads by Sonnet 5.6 (Claude Code 2.1.358) in the C5/C6 ind-silent sets
    that the v0.3 single-file parser missed: multi-file or compound cat/git commands. Each replays the
    recorded command and stdout ({CWD} = work tree, owner names in ls output replaced) against a tree
    holding the contract text as it was before the turn-7 change, and must lease it via Bash-witness."""
    FIX = json.loads(Path(__file__).with_name("fixtures_v03_misses.json").read_text())["fixtures"]

    def test_fixture_set(self):
        self.assertEqual(len(self.FIX), 49)
        self.assertEqual(sum(f["set"] == "c5s" for f in self.FIX), 23)

    def test_every_v03_miss_is_witnessed_and_change_noticed(self):
        for f in self.FIX:
            with self.subTest(key=f["key"]), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                c = root / "proj" / f["contract"]
                c.parent.mkdir(parents=True)
                c.write_text(f["contract_text"])
                s = Session(root)
                sub = lambda x: x.replace("{CWD}", str(root / "proj"))
                s.call("PostToolUse", tool_name="Bash", tool_input={"command": sub(f["command"])},
                       tool_response={"stdout": sub(f["stdout"]), "stderr": "", "interrupted": False})
                how = {e["path"]: e["how"] for e in s.log() if e["event"] == "lease"}
                self.assertEqual(how.get(str(c)), "Bash-witness")
                c.write_text(f["contract_text"] + "\nChanged out of band.\n")
                self.assertIn(f["contract"], ctx(s.call("UserPromptSubmit", prompt="turn 7")) or "")
