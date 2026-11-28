"""Running probes safely.

Three safety properties, each from a specific line of Project Context.md:

* **Worktree isolation** (§4): "run probes in a git worktree on current HEAD.
  Never two writers on one tree." The probe fork executes code; it must not be
  able to touch the tree the session is working in.

* **The kill switch** (§5): "Ship a kill switch -- a bad probe is worse than no
  probe." `Config.probes_enabled` defaults to False. Layer 2 is off until Layer
  1 has earned trust (§6.3), and it stays switchable from the environment.

* **Never inject an unexecuted probe** (§5): a `PairResult` carries
  `executed`, and it is only True when the expected value came from a real run.
"""

from __future__ import annotations

import contextlib
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from adrift.config import Config
from adrift.findings import Evidence, EvidenceKind, Finding, Verdict
from adrift.probes.client import AgentClient, AgentReply
from adrift.probes.paired import PairedProbe, PairResult, grade_pair
from adrift.probes.quarantine import ProbeStatus, QuarantineLedger

__all__ = ["ProbeRunner", "ProbesDisabled", "probe_findings", "worktree"]

NAME = "paired_probe"


class ProbesDisabled(RuntimeError):
    """Raised only when a probe run is requested explicitly with probes off."""


@contextlib.contextmanager
def worktree(repo: str | Path, ref: str = "HEAD") -> Iterator[Path]:
    """A throwaway git worktree at `ref`, removed on exit.

    Falls back to a plain copy when the directory is not a git repository, so
    a probe still runs against an isolated tree rather than the live one. The
    invariant that matters is "never two writers on one tree", not "git".
    """
    repo_path = Path(repo)
    target = Path(tempfile.mkdtemp(prefix="adrift-probe-"))
    scratch = target / "tree"
    is_git = (repo_path / ".git").exists()

    if is_git:
        completed = subprocess.run(
            ["git", "worktree", "add", "--detach", str(scratch), ref],
            cwd=str(repo_path), capture_output=True, text=True,
        )
        if completed.returncode != 0:
            is_git = False

    if not is_git:
        shutil.copytree(repo_path, scratch,
                        ignore=shutil.ignore_patterns(
                            ".git", ".venv", "node_modules", "__pycache__", ".adrift"))

    try:
        yield scratch
    finally:
        if is_git:
            subprocess.run(["git", "worktree", "remove", "--force", str(scratch)],
                           cwd=str(repo_path), capture_output=True, text=True)
        shutil.rmtree(target, ignore_errors=True)


@dataclass
class ProbeRunner:
    """Puts a paired probe to a fork and grades both halves."""

    client: AgentClient
    config: Config = None
    ledger: QuarantineLedger = None

    def __post_init__(self):
        if self.config is None:
            self.config = Config()
        if self.ledger is None:
            self.ledger = QuarantineLedger(threshold=self.config.quarantine_after_failures)

    @property
    def enabled(self) -> bool:
        return bool(self.config.probes_enabled)

    def run(self, probe: PairedProbe, cwd: str | Path | None = None,
            strict: bool = False) -> PairResult | None:
        """Run both halves, or return None if the probe must not run.

        Returns None -- rather than raising -- when probes are off or the probe
        is quarantined, because "do nothing" is the correct behaviour of a
        disabled active tool and the caller should not have to handle it.
        """
        if not self.enabled:
            if strict:
                raise ProbesDisabled(
                    "probes are disabled; set ADRIFT_PROBES=on or "
                    "Config(probes_enabled=True)"
                )
            return None
        if not self.ledger.is_runnable(probe.probe_id):
            return None

        describe = self.client.ask(probe.describe.render(), cwd=cwd, tools=False)
        execute = self.client.ask(probe.execute.render(), cwd=cwd, tools=False)

        result = grade_pair(probe, describe.text if describe.ok else "",
                            execute.text if execute.ok else "")
        status = self.ledger.record(probe.probe_id,
                                    result.describe_passed and result.execute_passed)

        if status is ProbeStatus.SUSPECT:
            self._run_control(probe, cwd)
        return result

    def _run_control(self, probe: PairedProbe, cwd) -> ProbeStatus:
        """Ask a fork that *can* see the artifact.

        If it also fails, the probe is the problem, not the session.
        """
        reply: AgentReply = self.client.ask(
            probe.execute.render().replace("Without opening the file, state",
                                           "Open the file if you need to, then state"),
            cwd=cwd, tools=True,
        )
        control_passed = reply.ok and probe.execute.grade(reply.text)
        return self.ledger.record_control(probe.probe_id, control_passed)


def probe_findings(results, config: Config | None = None) -> list[Finding]:
    """Turn probe results into findings.

    Only drift -- described correctly, executed incorrectly -- is a finding. An
    agent that gets both halves wrong has a visible problem the session will
    surface on its own; the point of this layer is the invisible one.
    """
    cfg = config or Config()
    out: list[Finding] = []
    for result in results:
        if result is None or not result.is_drift:
            continue
        out.append(Finding(
            detector=NAME,
            verdict=Verdict.FAIL,
            subject=result.subject,
            message=(
                f"The session described `{result.subject}` correctly but could "
                f"not say what it evaluates to. Its account of this file is "
                f"fluent and its model of it is wrong."
            ),
            injectable=cfg.probes_enabled and result.executed,
            evidence=(
                Evidence(EvidenceKind.EXECUTION,
                         "the expected value was obtained by running the file, "
                         "not by asking a model",
                         ref=result.subject),
            ),
            meta={"probe": True, "executed": result.executed,
                  "verdict": result.verdict, "probe_id": result.probe_id},
        ))
    return out
