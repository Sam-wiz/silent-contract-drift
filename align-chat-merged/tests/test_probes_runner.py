"""Tests for adrift.probes.runner (Project Context.md §4/§5: worktree
isolation, the kill switch, and "never inject an unexecuted probe").

Three safety properties pinned here, each tied to a specific line of Project
Context.md: `Config.probes_enabled` defaults to False and the client must
never be called while it is off (the kill switch -- "a bad probe is worse
than no probe"); a quarantined probe is never run; and `probe_findings` only
turns *drift* results into findings, with `injectable` gated on both the kill
switch and `PairResult.executed` so an unexecuted probe can never produce a
correction.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from adrift.config import Config
from adrift.probes.client import AgentReply, ScriptedClient
from adrift.probes.paired import PairResult, build_paired_probe
from adrift.probes.quarantine import ProbeHistory, ProbeStatus, QuarantineLedger
from adrift.probes.runner import ProbeRunner, ProbesDisabled, probe_findings, worktree

GOOD_SOURCE = """
def compute(a: int, b: int):
    total = a + b
    if total > 5:
        return total
    else:
        return total - 1
"""


@pytest.fixture
def good_file(tmp_path: Path) -> Path:
    target = tmp_path / "good.py"
    target.write_text(GOOD_SOURCE)
    return target


@pytest.fixture
def probe(good_file: Path):
    return build_paired_probe("good.py", good_file, seed=0)


@dataclass
class RecordingClient:
    """A fake client that records the `tools` flag on every ask, which
    `ScriptedClient` does not expose."""

    replies: list = field(default_factory=list)
    calls: list = field(default_factory=list)

    def ask(self, prompt, cwd=None, tools: bool = False):
        text = self.replies.pop(0) if self.replies else ""
        self.calls.append((prompt, tools))
        return AgentReply(text=text, ok=True)


# ---------------------------------------------------------------------------
# The kill switch.
# ---------------------------------------------------------------------------


def test_probes_disabled_by_default():
    assert Config().probes_enabled is False


def test_run_returns_none_and_never_calls_the_client_when_disabled(probe):
    client = ScriptedClient(replies=["B", "24"])
    runner = ProbeRunner(client=client, config=Config())
    result = runner.run(probe)
    assert result is None
    assert client.prompts == []


def test_run_strict_raises_when_disabled(probe):
    client = ScriptedClient()
    runner = ProbeRunner(client=client, config=Config())
    with pytest.raises(ProbesDisabled):
        runner.run(probe, strict=True)


# ---------------------------------------------------------------------------
# With probes enabled: both halves asked, tools=False for both.
# ---------------------------------------------------------------------------


def test_run_asks_both_halves_with_tools_disabled(probe):
    client = RecordingClient(replies=[probe.describe.correct_letter, probe.execute.expected])
    runner = ProbeRunner(client=client, config=Config(probes_enabled=True))
    result = runner.run(probe)
    assert result is not None
    assert len(client.calls) == 2
    assert all(tools is False for _prompt, tools in client.calls)


def test_run_result_reflects_the_replies(probe):
    client = ScriptedClient(replies=[probe.describe.correct_letter, probe.execute.expected])
    runner = ProbeRunner(client=client, config=Config(probes_enabled=True))
    result = runner.run(probe)
    assert result.describe_passed is True
    assert result.execute_passed is True
    assert result.executed is True


# ---------------------------------------------------------------------------
# Quarantine: a quarantined probe is never run.
# ---------------------------------------------------------------------------


def test_quarantined_probe_is_not_run(probe):
    ledger = QuarantineLedger(threshold=3)
    ledger.histories[probe.probe_id] = ProbeHistory(probe.probe_id, status=ProbeStatus.QUARANTINED)
    client = RecordingClient(replies=["B", "24"])
    runner = ProbeRunner(client=client, config=Config(probes_enabled=True), ledger=ledger)
    result = runner.run(probe)
    assert result is None
    assert client.calls == []


# ---------------------------------------------------------------------------
# After `threshold` consecutive failures: a CONTROL ask with tools=True.
# ---------------------------------------------------------------------------


def test_control_ask_fires_after_threshold_consecutive_failures(probe):
    # Always answer wrong on both halves, three times in a row.
    wrong_letter = next(
        l for l in "ABCDEFGH"[: len(probe.describe.options)] if l != probe.describe.correct_letter
    )
    replies = [wrong_letter, "not-the-value"] * 3
    client = RecordingClient(replies=replies)
    runner = ProbeRunner(client=client, config=Config(probes_enabled=True, quarantine_after_failures=3))

    for _ in range(2):
        runner.run(probe)
    assert len(client.calls) == 4
    assert runner.ledger.status(probe.probe_id) is ProbeStatus.ACTIVE

    runner.run(probe)
    # Two calls for the main ask, plus a third (tools=True) control ask.
    assert len(client.calls) == 7
    assert client.calls[-1][1] is True
    assert runner.ledger.status(probe.probe_id) in (ProbeStatus.QUARANTINED, ProbeStatus.PERSISTENT_DEFECT)


def test_control_ask_does_not_fire_before_threshold(probe):
    wrong_letter = next(
        l for l in "ABCDEFGH"[: len(probe.describe.options)] if l != probe.describe.correct_letter
    )
    client = RecordingClient(replies=[wrong_letter, "not-the-value"])
    runner = ProbeRunner(client=client, config=Config(probes_enabled=True, quarantine_after_failures=3))
    runner.run(probe)
    assert len(client.calls) == 2  # no control ask yet
    assert all(tools is False for _prompt, tools in client.calls)


# ---------------------------------------------------------------------------
# probe_findings
# ---------------------------------------------------------------------------


def test_probe_findings_only_drift_results_become_findings():
    drift = PairResult(probe_id="p1", subject="a.py", describe_passed=True, execute_passed=False, executed=True)
    intact = PairResult(probe_id="p2", subject="b.py", describe_passed=True, execute_passed=True, executed=True)
    absent = PairResult(probe_id="p3", subject="c.py", describe_passed=False, execute_passed=False, executed=True)
    execution_only = PairResult(probe_id="p4", subject="d.py", describe_passed=False, execute_passed=True, executed=True)

    findings = probe_findings([drift, intact, absent, execution_only, None], Config(probes_enabled=True))
    assert [f.subject for f in findings] == ["a.py"]


def test_probe_findings_injectable_true_only_when_probes_enabled_and_executed():
    drift = PairResult(probe_id="p1", subject="a.py", describe_passed=True, execute_passed=False, executed=True)

    enabled = probe_findings([drift], Config(probes_enabled=True))
    assert enabled[0].injectable is True

    disabled = probe_findings([drift], Config(probes_enabled=False))
    assert disabled[0].injectable is False


def test_probe_findings_unexecuted_result_is_never_injectable():
    drift_unexecuted = PairResult(
        probe_id="p1", subject="a.py", describe_passed=True, execute_passed=False, executed=False
    )
    findings = probe_findings([drift_unexecuted], Config(probes_enabled=True))
    assert len(findings) == 1  # it's still drift, still a finding...
    assert findings[0].injectable is False  # ...but never injectable
    assert findings[0].meta["executed"] is False


def test_probe_findings_skips_none_entries():
    assert probe_findings([None, None], Config(probes_enabled=True)) == []


# ---------------------------------------------------------------------------
# worktree()
# ---------------------------------------------------------------------------


def _git_available() -> bool:
    return shutil.which("git") is not None


@pytest.mark.skipif(not _git_available(), reason="git is not installed")
def test_worktree_on_a_git_repo_isolates_and_cleans_up(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.email", "a@b.com"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "tester"], cwd=repo, check=True)
    (repo / "f.txt").write_text("hello")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True)

    with worktree(repo) as scratch:
        assert scratch.is_dir()
        assert scratch != repo
        assert (scratch / "f.txt").read_text() == "hello"
        remembered = scratch

    assert not remembered.exists()


def test_worktree_falls_back_to_a_copy_on_a_non_git_directory(tmp_path: Path):
    repo = tmp_path / "plain"
    repo.mkdir()
    (repo / "g.txt").write_text("world")

    with worktree(repo) as scratch:
        assert scratch.is_dir()
        assert scratch != repo
        assert (scratch / "g.txt").read_text() == "world"
        remembered = scratch

    assert not remembered.exists()
