"""Tests for adrift.findings (Project Context.md §6.4, §2, §6.5).

Two rules from Project Context.md are enforced by these types rather than by
discipline, and the tests below pin both down directly:

* §6.4 -- binary verdicts, never scores. `Verdict` must have exactly two
  members; nothing here should ever be mistaken for "73/100".
* §2 / §6.5 -- inject only what is provable. `FindingSet.injectable()` must
  return only findings that are both failed *and* marked injectable.
"""

from __future__ import annotations

import pytest

from adrift.findings import Evidence, EvidenceKind, Finding, FindingSet, Verdict


# ---------------------------------------------------------------------------
# Verdict: binary, never scores
# ---------------------------------------------------------------------------


def test_verdict_has_exactly_two_members():
    # This is the enforcement of Project Context.md §6.4: no severity float,
    # no confidence percentage, no aggregate number.
    assert len(list(Verdict)) == 2


def test_verdict_member_values_are_pass_and_fail():
    assert {v.value for v in Verdict} == {"pass", "fail"}


# ---------------------------------------------------------------------------
# EvidenceKind / Evidence
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "kind,value",
    [
        (EvidenceKind.TOOL_LOG, "tool_log"),
        (EvidenceKind.FILE, "file"),
        (EvidenceKind.EXECUTION, "execution"),
        (EvidenceKind.INSTRUCTION, "instruction"),
        (EvidenceKind.INFERENCE, "inference"),
    ],
)
def test_evidence_kind_values(kind, value):
    assert kind.value == value


def test_evidence_to_dict():
    ev = Evidence(kind=EvidenceKind.FILE, detail="scoring.py exists", ref="scoring.py")
    assert ev.to_dict() == {"kind": "file", "detail": "scoring.py exists", "ref": "scoring.py"}


def test_evidence_ref_defaults_to_empty_string():
    ev = Evidence(kind=EvidenceKind.INFERENCE, detail="probably")
    assert ev.ref == ""
    assert ev.to_dict()["ref"] == ""


# ---------------------------------------------------------------------------
# Finding
# ---------------------------------------------------------------------------


def test_finding_failed_true_for_fail_verdict():
    f = Finding(detector="coverage_gap", verdict=Verdict.FAIL, subject="a.py", message="never read")
    assert f.failed is True


def test_finding_failed_false_for_pass_verdict():
    f = Finding(detector="coverage_gap", verdict=Verdict.PASS, subject="a.py", message="read")
    assert f.failed is False


def test_finding_injectable_defaults_to_false():
    f = Finding(detector="d", verdict=Verdict.FAIL, subject="a.py", message="m")
    assert f.injectable is False


def test_finding_other_defaults():
    f = Finding(detector="d", verdict=Verdict.PASS, subject="s", message="m")
    assert f.turn == 0
    assert f.seq == 0
    assert f.evidence == ()
    assert f.confidence == "direct"
    assert f.meta == {}


def test_finding_to_dict_round_trip_shape():
    ev = Evidence(kind=EvidenceKind.FILE, detail="d", ref="a.py")
    f = Finding(
        detector="coverage_gap",
        verdict=Verdict.FAIL,
        subject="a.py",
        message="the SDK file was never read",
        turn=2,
        seq=5,
        injectable=True,
        evidence=(ev,),
        confidence="direct",
        meta={"k": "v"},
    )
    assert f.to_dict() == {
        "detector": "coverage_gap",
        "verdict": "fail",
        "subject": "a.py",
        "message": "the SDK file was never read",
        "turn": 2,
        "seq": 5,
        "injectable": True,
        "confidence": "direct",
        "evidence": [{"kind": "file", "detail": "d", "ref": "a.py"}],
        "meta": {"k": "v"},
    }


def test_finding_to_dict_verdict_and_evidence_kind_are_plain_strings():
    # The dict form must be JSON-safe: no Enum members leaking through.
    f = Finding(detector="d", verdict=Verdict.PASS, subject="s", message="m")
    as_dict = f.to_dict()
    assert isinstance(as_dict["verdict"], str)
    assert as_dict["verdict"] == "pass"


# ---------------------------------------------------------------------------
# FindingSet
# ---------------------------------------------------------------------------


def _f(detector, verdict, subject, injectable=False):
    return Finding(detector=detector, verdict=verdict, subject=subject, message="m", injectable=injectable)


def test_finding_set_of_and_iter_and_len():
    findings = [_f("d1", Verdict.FAIL, "a.py"), _f("d2", Verdict.PASS, "b.py")]
    fs = FindingSet.of(findings)
    assert len(fs) == 2
    assert list(fs) == findings


def test_finding_set_default_is_empty():
    fs = FindingSet()
    assert fs.findings == ()
    assert len(fs) == 0


def test_finding_set_bool_empty_is_falsy():
    assert bool(FindingSet.of([])) is False
    assert bool(FindingSet()) is False


def test_finding_set_bool_nonempty_is_truthy():
    fs = FindingSet.of([_f("d", Verdict.FAIL, "a.py")])
    assert bool(fs) is True


def test_finding_set_failures_drops_passes():
    fs = FindingSet.of([_f("d1", Verdict.FAIL, "a.py"), _f("d2", Verdict.PASS, "b.py")])
    failures = fs.failures()
    assert len(failures) == 1
    assert failures.findings[0].subject == "a.py"


def test_finding_set_injectable_requires_both_failed_and_injectable():
    fs = FindingSet.of(
        [
            _f("d1", Verdict.FAIL, "a.py", injectable=True),   # failed + injectable -> kept
            _f("d2", Verdict.FAIL, "b.py", injectable=False),  # failed, not injectable -> dropped
            _f("d3", Verdict.PASS, "c.py", injectable=True),   # injectable, not failed -> dropped
            _f("d4", Verdict.PASS, "d.py", injectable=False),  # neither -> dropped
        ]
    )
    injectable = fs.injectable()
    assert len(injectable) == 1
    assert injectable.findings[0].subject == "a.py"


def test_finding_set_report_only_is_failed_but_not_injectable():
    fs = FindingSet.of(
        [
            _f("d1", Verdict.FAIL, "a.py", injectable=True),
            _f("d2", Verdict.FAIL, "b.py", injectable=False),
            _f("d3", Verdict.PASS, "c.py", injectable=False),
        ]
    )
    report_only = fs.report_only()
    assert len(report_only) == 1
    assert report_only.findings[0].subject == "b.py"


def test_finding_set_injectable_and_report_only_partition_the_failures():
    fs = FindingSet.of(
        [
            _f("d1", Verdict.FAIL, "a.py", injectable=True),
            _f("d2", Verdict.FAIL, "b.py", injectable=False),
            _f("d3", Verdict.PASS, "c.py", injectable=True),
        ]
    )
    injectable_subjects = {f.subject for f in fs.injectable()}
    report_only_subjects = {f.subject for f in fs.report_only()}
    assert injectable_subjects.isdisjoint(report_only_subjects)
    assert injectable_subjects | report_only_subjects == {"a.py", "b.py"}


def test_finding_set_by_detector():
    fs = FindingSet.of(
        [
            _f("coverage_gap", Verdict.FAIL, "a.py"),
            _f("staleness", Verdict.FAIL, "b.py"),
            _f("coverage_gap", Verdict.PASS, "c.py"),
        ]
    )
    subset = fs.by_detector("coverage_gap")
    assert len(subset) == 2
    assert {f.subject for f in subset} == {"a.py", "c.py"}


def test_finding_set_by_detector_no_match_is_empty():
    fs = FindingSet.of([_f("coverage_gap", Verdict.FAIL, "a.py")])
    assert len(fs.by_detector("nonexistent")) == 0


def test_finding_set_subjects_preserve_order_and_dedupe():
    fs = FindingSet.of(
        [
            _f("d1", Verdict.FAIL, "b.py"),
            _f("d2", Verdict.FAIL, "a.py"),
            _f("d3", Verdict.FAIL, "b.py"),
        ]
    )
    assert fs.subjects() == ("b.py", "a.py")


def test_finding_set_detectors_preserve_order_and_dedupe():
    fs = FindingSet.of(
        [
            _f("coverage_gap", Verdict.FAIL, "a.py"),
            _f("staleness", Verdict.FAIL, "b.py"),
            _f("coverage_gap", Verdict.PASS, "c.py"),
        ]
    )
    assert fs.detectors() == ("coverage_gap", "staleness")


def test_finding_set_to_dict():
    fs = FindingSet.of([_f("d1", Verdict.FAIL, "a.py"), _f("d2", Verdict.PASS, "b.py")])
    assert fs.to_dict() == {"findings": [fs.findings[0].to_dict(), fs.findings[1].to_dict()]}
