"""Layer 1: the mechanical detectors.

Deterministic, cheap, no model in the loop, and shipped first on purpose
(Project Context.md §6.3). Every detector here answers a question the tool log
or the filesystem can settle on its own.
"""

from __future__ import annotations

from typing import Iterable, Sequence

from adrift.detectors import (
    coverage_gap,
    dangling_requirement,
    scope_drift,
    staleness,
    test_weakening,
)
from adrift.detectors.base import Detector, DetectorContext, tool_pairs
from adrift.findings import FindingSet

__all__ = [
    "DETECTORS",
    "Detector",
    "DetectorContext",
    "FindingSet",
    "coverage_gap",
    "dangling_requirement",
    "get",
    "run_all",
    "scope_drift",
    "staleness",
    "test_weakening",
    "tool_pairs",
]

#: Ordered flagship first -- coverage gap is the one that would have caught the
#: origin incident, and it leads the report.
DETECTORS: tuple[Detector, ...] = (
    coverage_gap.CoverageGapDetector(),
    staleness.StalenessDetector(),
    test_weakening.TestWeakeningDetector(),
    scope_drift.ScopeDriftDetector(),
    dangling_requirement.DanglingRequirementDetector(),
)


def get(name: str) -> Detector:
    for detector in DETECTORS:
        if detector.name == name:
            return detector
    raise KeyError(f"unknown detector {name!r}")


def run_all(
    ctx: DetectorContext,
    only: Sequence[str] | None = None,
    skip: Iterable[str] = (),
) -> FindingSet:
    """Run every detector against one context."""
    skip = set(skip)
    findings = []
    for detector in DETECTORS:
        if only is not None and detector.name not in only:
            continue
        if detector.name in skip:
            continue
        findings.extend(detector.run(ctx))
    findings.sort(key=lambda f: (f.seq, f.detector, f.subject))
    return FindingSet.of(findings)
