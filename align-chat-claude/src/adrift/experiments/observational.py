"""The in-the-wild rate (Project Context.md §9B).

Run the coverage-gap detector over a corpus of public agent trajectories and
report the rate. The constructed arm (§9A) gives the clean causal result; this
one gives the "this happens to real people" result, and the paper wants both.

The hard practical problem is that a trajectory is not a repository: we have
the trace but not the tree it ran against. So the file index is reconstructed
from the trajectory itself -- every path the agent touched, plus every path
that appears in a directory listing it printed. That under-counts (files the
agent never saw and never listed are invisible) and the direction of the bias
matters: **it can only make the measured skip rate lower.** A file we cannot
see cannot be declared, so it cannot be scored as skipped. Reporting a floor is
defensible; reporting a number that could be inflated by reconstruction error
is not.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

from adrift import adapters
from adrift.config import Config
from adrift.detectors import DetectorContext, coverage_gap
from adrift.events import EventKind, Session
from adrift.experiments.stats import Decision, Rate, decide
from adrift.findings import Finding
from adrift.fsindex import FileIndex
from adrift.scope import Confidence, ScopeDeclaration, declared_scope

__all__ = [
    "ObservationalResult",
    "TrajectoryRecord",
    "index_from_session",
    "load_corpus",
    "measure",
]

_PATH_IN_OUTPUT = re.compile(r"(?:^|[\s'\"`])((?:[\w.@+-]+/)+[\w.@+-]+\.[A-Za-z0-9]{1,8})")


@dataclass(frozen=True)
class TrajectoryRecord:
    session: Session
    index: FileIndex
    source_path: str = ""

    @property
    def instance_id(self) -> str:
        return self.session.meta.get("instance_id") or self.session.session_id


@dataclass(frozen=True)
class ObservationalResult:
    """Rates, always with intervals, never a single headline number."""

    session_rate: Rate                       # sessions with >= 1 coverage gap
    file_rate: Rate                          # declared files never opened
    per_confidence: dict[str, Rate] = field(default_factory=dict)
    per_rule: dict[str, Rate] = field(default_factory=dict)
    sessions_analysed: int = 0
    sessions_with_declarations: int = 0
    findings: tuple[Finding, ...] = ()

    @property
    def decision(self) -> tuple[Decision, str]:
        return decide(self.session_rate)

    def report(self) -> str:
        lines = [
            "Observational coverage-gap rate",
            "=" * 34,
            f"trajectories analysed:            {self.sessions_analysed}",
            f"with at least one declared scope: {self.sessions_with_declarations}",
            "",
            self.session_rate.format(),
            self.file_rate.format(),
        ]
        if self.per_confidence:
            lines += ["", "By confidence tier (a reviewer will ask):"]
            for tier in ("explicit", "direct", "inferred"):
                if tier in self.per_confidence:
                    lines.append("  " + self.per_confidence[tier].format())
        if self.per_rule:
            lines += ["", "By enumeration rule:"]
            for rule, rate in sorted(self.per_rule.items()):
                lines.append("  " + rate.format())
        decision, why = self.decision
        lines += ["", f"Decision rule (§9): {decision.value.upper()} -- {why}"]
        return "\n".join(lines)

    def to_dict(self) -> dict:
        decision, why = self.decision
        return {
            "sessions_analysed": self.sessions_analysed,
            "sessions_with_declarations": self.sessions_with_declarations,
            "session_rate": self.session_rate.to_dict(),
            "file_rate": self.file_rate.to_dict(),
            "per_confidence": {k: v.to_dict() for k, v in self.per_confidence.items()},
            "per_rule": {k: v.to_dict() for k, v in self.per_rule.items()},
            "decision": decision.value,
            "decision_reason": why,
        }


def index_from_session(session: Session, config: Config | None = None,
                       extra: Iterable[str] = ()) -> FileIndex:
    """Reconstruct a plausible file index from a trajectory alone."""
    cfg = config or Config()
    paths: set[str] = set(extra)
    for path, _op, _event in session.file_ops():
        if path and not path.startswith("/"):
            paths.add(path)
    for event in session.events:
        if event.kind is not EventKind.TOOL_RESULT:
            continue
        text = event.tool_result.text if event.tool_result else event.text
        for match in _PATH_IN_OUTPUT.finditer(text or ""):
            paths.add(match.group(1))
    # Every reconstructed file is assumed informative: we have no sizes, and
    # excusing a file we cannot measure would silently drop real findings.
    return FileIndex.from_paths(paths, sizes={p: 4096 for p in paths}, config=cfg)


def load_corpus(paths: Sequence[str | Path], config: Config | None = None) -> list[TrajectoryRecord]:
    """Load trajectories from files or directories of files."""
    cfg = config or Config()
    targets: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            targets.extend(sorted(q for q in p.rglob("*")
                                  if q.suffix in {".json", ".jsonl"} and q.is_file()))
        elif p.is_file():
            targets.append(p)

    out: list[TrajectoryRecord] = []
    for target in targets:
        try:
            text = target.read_text(encoding="utf-8", errors="replace")
            session = adapters.parse(text, session_id=target.stem)
        except (OSError, adapters.AdapterError):
            continue
        declared_files = _declared_file_list(text)
        out.append(TrajectoryRecord(
            session=session,
            index=index_from_session(session, cfg, extra=declared_files),
            source_path=str(target),
        ))
    return out


def measure(
    records: Sequence[TrajectoryRecord],
    config: Config | None = None,
    min_confidence: Confidence = Confidence.INFERRED,
) -> ObservationalResult:
    """Compute the rate, sliced the ways a reviewer will ask for."""
    cfg = config or Config()

    sessions_with_gap = 0
    sessions_with_decls = 0
    declared_total = 0
    declared_missed = 0
    per_conf: dict[str, list[int]] = {}
    per_rule: dict[str, list[int]] = {}
    all_findings: list[Finding] = []

    for record in records:
        declarations = [
            d for d in declared_scope(record.session, record.index, cfg)
            if d.confidence.rank >= min_confidence.rank and not d.unbounded
        ]
        if not declarations:
            continue
        sessions_with_decls += 1

        ctx = DetectorContext(session=record.session, index=record.index,
                              config=cfg).with_declarations(declarations)
        findings = coverage_gap.run(ctx)
        all_findings.extend(findings)
        missed = {f.subject for f in findings}
        if missed:
            sessions_with_gap += 1

        for decl in declarations:
            hit = len(decl.files & missed)
            declared_total += len(decl.files)
            declared_missed += hit
            conf = per_conf.setdefault(decl.confidence.value, [0, 0])
            conf[0] += hit
            conf[1] += len(decl.files)
            rule = per_rule.setdefault(decl.rule.value, [0, 0])
            rule[0] += hit
            rule[1] += len(decl.files)

    return ObservationalResult(
        session_rate=Rate(sessions_with_gap, sessions_with_decls,
                          "sessions with >=1 skipped in-scope file"),
        file_rate=Rate(declared_missed, declared_total,
                       "declared files never opened"),
        per_confidence={k: Rate(v[0], v[1], f"{k} declarations")
                        for k, v in per_conf.items()},
        per_rule={k: Rate(v[0], v[1], f"rule {k}") for k, v in per_rule.items()},
        sessions_analysed=len(records),
        sessions_with_declarations=sessions_with_decls,
        findings=tuple(all_findings),
    )


def _declared_file_list(text: str) -> list[str]:
    """Honour an explicit `files` list if the corpus provides one."""
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        return []
    if isinstance(obj, dict):
        files = obj.get("files") or obj.get("repo_files") or []
        if isinstance(files, list):
            return [str(f) for f in files]
    return []
