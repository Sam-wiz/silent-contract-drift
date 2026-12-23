"""Tests for adrift.probes.client (Project Context.md §4, the `/btw`
property, and §5(e), "our own probes can poison the session").

Two properties this interface has to preserve by construction: **the answer
is discarded** (every ask is a fresh session, verified here by asserting the
`--session-id` differs across calls) and **tools are off by default** (a
probe the agent can go and look up an answer to is not a probe). No test in
this file makes a real subprocess call to a model -- `ClaudeCodeClient` is
only ever exercised with `subprocess.run` monkeypatched.
"""

from __future__ import annotations

import json
import subprocess

import pytest

from adrift.probes.client import AgentReply, ClaudeCodeClient, ScriptedClient

# ---------------------------------------------------------------------------
# ScriptedClient
# ---------------------------------------------------------------------------


def test_scripted_client_pops_replies_in_order():
    client = ScriptedClient(replies=["first", "second"])
    assert client.ask("p1").text == "first"
    assert client.ask("p2").text == "second"


def test_scripted_client_falls_back_to_default_when_replies_exhausted():
    client = ScriptedClient(replies=["only"], default="fallback")
    client.ask("p1")
    assert client.ask("p2").text == "fallback"
    assert client.ask("p3").text == "fallback"


def test_scripted_client_records_prompts():
    client = ScriptedClient(replies=["a", "b"])
    client.ask("prompt one")
    client.ask("prompt two")
    assert client.prompts == ["prompt one", "prompt two"]


def test_scripted_client_default_ok_true():
    client = ScriptedClient(default="x")
    reply = client.ask("p")
    assert reply.ok is True
    assert reply.text == "x"


# ---------------------------------------------------------------------------
# ClaudeCodeClient -- always via a monkeypatched subprocess.run
# ---------------------------------------------------------------------------


class _FakeCompleted:
    def __init__(self, returncode=0, stdout="", stderr=""):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr


def _ok_json_run(payload):
    def _run(argv, capture_output, text, timeout, cwd=None):
        return _FakeCompleted(0, json.dumps(payload), "")
    return _run


def test_argv_contains_required_flags(monkeypatch):
    captured = {}

    def fake_run(argv, capture_output, text, timeout, cwd=None):
        captured["argv"] = argv
        return _FakeCompleted(0, '{"result": "ok", "is_error": false}', "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    client = ClaudeCodeClient(model="sonnet")
    client.ask("hello", tools=False)

    argv = captured["argv"]
    assert "--model" in argv
    assert "-p" in argv
    assert "--output-format" in argv
    assert "json" in argv
    assert "--session-id" in argv


def test_tools_false_adds_disallowed_tools(monkeypatch):
    captured = {}

    def fake_run(argv, capture_output, text, timeout, cwd=None):
        captured["argv"] = argv
        return _FakeCompleted(0, '{"result": "ok", "is_error": false}', "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    client = ClaudeCodeClient()
    client.ask("hello", tools=False)
    assert "--disallowed-tools" in captured["argv"]
    assert "--permission-mode" not in captured["argv"]


def test_tools_true_adds_bypass_permissions(monkeypatch):
    captured = {}

    def fake_run(argv, capture_output, text, timeout, cwd=None):
        captured["argv"] = argv
        return _FakeCompleted(0, '{"result": "ok", "is_error": false}', "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    client = ClaudeCodeClient()
    client.ask("hello", tools=True)
    assert "--permission-mode" in captured["argv"]
    assert "bypassPermissions" in captured["argv"]
    assert "--disallowed-tools" not in captured["argv"]


def test_each_ask_uses_a_fresh_session_id(monkeypatch):
    """The `/btw` discard property: no two asks share a session."""
    captured_argvs = []

    def fake_run(argv, capture_output, text, timeout, cwd=None):
        captured_argvs.append(argv)
        return _FakeCompleted(0, '{"result": "ok", "is_error": false}', "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    client = ClaudeCodeClient()
    client.ask("first ask")
    client.ask("second ask")

    session_ids = []
    for argv in captured_argvs:
        idx = argv.index("--session-id")
        session_ids.append(argv[idx + 1])
    assert len(session_ids) == 2
    assert session_ids[0] != session_ids[1]


def test_parses_result_and_is_error_from_json(monkeypatch):
    monkeypatch.setattr(
        subprocess, "run",
        _ok_json_run({"result": "the answer", "is_error": False, "session_id": "sid-1"}),
    )
    reply = ClaudeCodeClient().ask("hi")
    assert reply == AgentReply(
        text="the answer", ok=True, error="", session_id="sid-1",
        raw=json.dumps({"result": "the answer", "is_error": False, "session_id": "sid-1"}),
    )


def test_is_error_true_makes_ok_false(monkeypatch):
    monkeypatch.setattr(
        subprocess, "run",
        _ok_json_run({"result": "partial", "is_error": True, "session_id": "sid-2"}),
    )
    reply = ClaudeCodeClient().ask("hi")
    assert reply.ok is False


def test_handles_non_json_stdout(monkeypatch):
    def fake_run(argv, capture_output, text, timeout, cwd=None):
        return _FakeCompleted(0, "not json at all", "")

    monkeypatch.setattr(subprocess, "run", fake_run)
    reply = ClaudeCodeClient().ask("hi")
    assert reply.ok is True
    assert reply.text == "not json at all"


def test_returncode_nonzero_is_not_ok(monkeypatch):
    def fake_run(argv, capture_output, text, timeout, cwd=None):
        return _FakeCompleted(1, "", "boom stderr")

    monkeypatch.setattr(subprocess, "run", fake_run)
    reply = ClaudeCodeClient().ask("hi")
    assert reply.ok is False
    assert "boom stderr" in reply.error


def test_timeout_expired_is_not_ok_with_timeout_error(monkeypatch):
    def fake_run(argv, capture_output, text, timeout, cwd=None):
        raise subprocess.TimeoutExpired(cmd=argv, timeout=timeout)

    monkeypatch.setattr(subprocess, "run", fake_run)
    reply = ClaudeCodeClient().ask("hi")
    assert reply.ok is False
    assert reply.error == "timeout"


def test_os_error_is_not_ok(monkeypatch):
    def fake_run(argv, capture_output, text, timeout, cwd=None):
        raise OSError("no such binary")

    monkeypatch.setattr(subprocess, "run", fake_run)
    reply = ClaudeCodeClient().ask("hi")
    assert reply.ok is False
    assert "OSError" in reply.error
