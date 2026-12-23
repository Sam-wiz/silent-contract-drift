"""Quarantine for repeatedly-failing probes.

Project Context.md §8 lists this as an open question and names the shape of the
answer:

    A probe that keeps failing is either a real persistent defect or a bad
    probe, and the failure alone cannot distinguish them. This is exactly what
    GLM's refine agent exists to catch. Needs a design.

Here is the design. The failure alone cannot distinguish them, so we stop
relying on the failure alone and add a **control**: the same probe, put to a
fork that has the artifact in front of it. That fork should pass trivially.

    control passes, session keeps failing  -> the session's model is wrong.
                                              PERSISTENT_DEFECT. Keep probing.
    control also fails                     -> the probe is ambiguous, or its
                                              expected value went stale.
                                              QUARANTINED. Stop asking.

The control is what GLM's refine agent is for -- verifying the environment is
robust rather than trusting the score. It costs one extra fork per suspicious
probe, which is why it only runs after `quarantine_after_failures` strikes
rather than on every failure.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from enum import Enum
from pathlib import Path
from typing import Mapping

__all__ = ["ProbeStatus", "QuarantineLedger", "ProbeHistory"]


class ProbeStatus(str, Enum):
    ACTIVE = "active"
    #: Failing, but not yet enough times to be worth the control run.
    SUSPECT = "suspect"
    #: The control failed too. The probe is the problem; stop asking it.
    QUARANTINED = "quarantined"
    #: The control passed and the session keeps failing. This is a real finding.
    PERSISTENT_DEFECT = "persistent_defect"


@dataclass
class ProbeHistory:
    probe_id: str
    runs: int = 0
    failures: int = 0
    consecutive_failures: int = 0
    control_runs: int = 0
    control_failures: int = 0
    status: ProbeStatus = ProbeStatus.ACTIVE

    def to_dict(self) -> dict:
        data = asdict(self)
        data["status"] = self.status.value
        return data

    @classmethod
    def from_dict(cls, raw: Mapping) -> "ProbeHistory":
        return cls(
            probe_id=raw["probe_id"],
            runs=int(raw.get("runs", 0)),
            failures=int(raw.get("failures", 0)),
            consecutive_failures=int(raw.get("consecutive_failures", 0)),
            control_runs=int(raw.get("control_runs", 0)),
            control_failures=int(raw.get("control_failures", 0)),
            status=ProbeStatus(raw.get("status", "active")),
        )


@dataclass
class QuarantineLedger:
    """Per-project probe history. Persisted alongside the timeline."""

    threshold: int = 3
    histories: dict[str, ProbeHistory] = field(default_factory=dict)

    # ---- recording -----------------------------------------------------

    def record(self, probe_id: str, passed: bool) -> ProbeStatus:
        history = self.histories.setdefault(probe_id, ProbeHistory(probe_id))
        history.runs += 1
        if passed:
            history.consecutive_failures = 0
            if history.status is ProbeStatus.SUSPECT:
                history.status = ProbeStatus.ACTIVE
        else:
            history.failures += 1
            history.consecutive_failures += 1
            if history.status is ProbeStatus.ACTIVE and \
                    history.consecutive_failures >= self.threshold:
                history.status = ProbeStatus.SUSPECT
        return history.status

    def record_control(self, probe_id: str, control_passed: bool) -> ProbeStatus:
        """Resolve a SUSPECT probe using a fork that can see the artifact."""
        history = self.histories.setdefault(probe_id, ProbeHistory(probe_id))
        history.control_runs += 1
        if control_passed:
            history.status = ProbeStatus.PERSISTENT_DEFECT
        else:
            history.control_failures += 1
            history.status = ProbeStatus.QUARANTINED
        return history.status

    # ---- queries -------------------------------------------------------

    def status(self, probe_id: str) -> ProbeStatus:
        history = self.histories.get(probe_id)
        return history.status if history else ProbeStatus.ACTIVE

    def needs_control(self, probe_id: str) -> bool:
        return self.status(probe_id) is ProbeStatus.SUSPECT

    def is_runnable(self, probe_id: str) -> bool:
        """Quarantined probes are never asked again."""
        return self.status(probe_id) is not ProbeStatus.QUARANTINED

    def quarantined(self) -> list[str]:
        return sorted(pid for pid, h in self.histories.items()
                      if h.status is ProbeStatus.QUARANTINED)

    def defects(self) -> list[str]:
        return sorted(pid for pid, h in self.histories.items()
                      if h.status is ProbeStatus.PERSISTENT_DEFECT)

    # ---- persistence ---------------------------------------------------

    def save(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({
            "threshold": self.threshold,
            "histories": {k: v.to_dict() for k, v in sorted(self.histories.items())},
        }, indent=2, sort_keys=True), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path, threshold: int = 3) -> "QuarantineLedger":
        target = Path(path)
        if not target.is_file():
            return cls(threshold=threshold)
        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return cls(threshold=threshold)
        return cls(
            threshold=int(raw.get("threshold", threshold)),
            histories={k: ProbeHistory.from_dict(v)
                       for k, v in raw.get("histories", {}).items()},
        )
