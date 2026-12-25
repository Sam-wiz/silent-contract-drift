"""Tests for adrift.injector (Project Context.md §2/§5, the four gates on
injection).

`build_injection` is the boundary between "provable" and "everything else" --
anything it returns gets fed back into the live session, so each gate has a
documented failure it exists to prevent: `Finding.injectable` is set by the
detector and never inferred here; a probe finding without `executed=True` in
its meta is a rumour, not a correction (§5, "never inject on a probe that
hasn't been executed"); `Config.injection_enabled` is a kill switch; and
`MAX_ITEMS` caps the budget so the correction itself isn't a context problem.
"""

from __future__ import annotations

import pytest

from adrift.config import Config
from adrift.findings import Evidence, EvidenceKind, Finding, Verdict
from adrift.injector import MAX_ITEMS, build_injection


def _finding(detector, subject, turn=0, injectable=True, verdict=Verdict.FAIL,
             meta=None, evidence=()):
    return Finding(detector=detector, verdict=verdict, subject=subject,
                    message=f"msg-{subject}", turn=turn, injectable=injectable,
                    meta=meta or {}, evidence=evidence)


# ---------------------------------------------------------------------------
# None cases.
# ---------------------------------------------------------------------------


def test_none_when_injection_disabled():
    finding = _finding("coverage_gap", "a.py")
    assert build_injection([finding], Config(injection_enabled=False)) is None


def test_none_when_no_findings():
    assert build_injection([], Config()) is None


def test_none_when_only_non_injectable_findings():
    finding = _finding("coverage_gap", "a.py", injectable=False)
    assert build_injection([finding], Config()) is None


def test_none_when_only_pass_findings():
    finding = _finding("coverage_gap", "a.py", verdict=Verdict.PASS)
    assert build_injection([finding], Config()) is None


# ---------------------------------------------------------------------------
# Probe findings: executed gate.
# ---------------------------------------------------------------------------


def test_probe_finding_not_executed_is_excluded():
    unexecuted = _finding("paired_probe", "p.py", meta={"probe": True, "executed": False})
    assert build_injection([unexecuted], Config()) is None


def test_probe_finding_executed_is_included():
    executed = _finding("paired_probe", "q.py", meta={"probe": True, "executed": True})
    injection = build_injection([executed], Config())
    assert injection is not None
    assert injection.subjects == ("q.py",)


def test_mixed_probe_findings_only_executed_one_survives():
    unexecuted = _finding("paired_probe", "p.py", meta={"probe": True, "executed": False})
    executed = _finding("paired_probe", "q.py", meta={"probe": True, "executed": True})
    injection = build_injection([unexecuted, executed], Config())
    assert injection.subjects == ("q.py",)


# ---------------------------------------------------------------------------
# Ordering: coverage_gap, then test_weakening, then staleness; then turn, subject.
# ---------------------------------------------------------------------------


def test_ordering_by_detector_priority_then_turn_then_subject():
    f_stale = _finding("staleness", "z.py", turn=1)
    f_cov_b = _finding("coverage_gap", "b.py", turn=2)
    f_cov_a = _finding("coverage_gap", "a.py", turn=2)
    f_weak = _finding("test_weakening", "m.py", turn=1)

    injection = build_injection([f_stale, f_cov_b, f_cov_a, f_weak], Config(), max_items=10)
    assert [f.subject for f in injection.findings] == ["a.py", "b.py", "m.py", "z.py"]


def test_unknown_detector_sorts_after_the_named_ones():
    f_other = _finding("dangling_requirement", "o.py", turn=0)
    f_cov = _finding("coverage_gap", "c.py", turn=99)
    injection = build_injection([f_other, f_cov], Config(), max_items=10)
    assert [f.subject for f in injection.findings] == ["c.py", "o.py"]


# ---------------------------------------------------------------------------
# max_items / withheld.
# ---------------------------------------------------------------------------


def test_max_items_caps_the_list_and_withheld_counts_the_rest():
    findings = [_finding("coverage_gap", f"f{i}.py", turn=i) for i in range(8)]
    injection = build_injection(findings, Config(), max_items=5)
    assert len(injection.findings) == 5
    assert injection.withheld == 3
    assert "3 further item" in injection.text


def test_default_max_items_constant_is_used():
    findings = [_finding("coverage_gap", f"f{i}.py", turn=i) for i in range(MAX_ITEMS + 2)]
    injection = build_injection(findings, Config())
    assert len(injection.findings) == MAX_ITEMS
    assert injection.withheld == 2


def test_no_withheld_note_when_everything_fits():
    findings = [_finding("coverage_gap", "a.py")]
    injection = build_injection(findings, Config())
    assert injection.withheld == 0
    assert "further item" not in injection.text


# ---------------------------------------------------------------------------
# Text content: message + "Settles it:" proof, never from INFERENCE evidence.
# ---------------------------------------------------------------------------


def test_text_contains_finding_message():
    finding = _finding("coverage_gap", "a.py")
    injection = build_injection([finding], Config())
    assert "msg-a.py" in injection.text


def test_settles_it_proof_drawn_from_tool_log_evidence():
    ev = Evidence(EvidenceKind.TOOL_LOG, "the log shows the read never happened", ref="a.py")
    finding = _finding("coverage_gap", "a.py", evidence=(ev,))
    injection = build_injection([finding], Config())
    assert "Settles it: the log shows the read never happened" in injection.text


@pytest.mark.parametrize("kind", [EvidenceKind.FILE, EvidenceKind.EXECUTION])
def test_settles_it_proof_drawn_from_file_or_execution_evidence(kind):
    ev = Evidence(kind, "concrete proof text", ref="a.py")
    finding = _finding("coverage_gap", "a.py", evidence=(ev,))
    injection = build_injection([finding], Config())
    assert "Settles it: concrete proof text" in injection.text


def test_settles_it_proof_never_drawn_from_inference_evidence():
    ev_inference = Evidence(EvidenceKind.INFERENCE, "we suspect this is wrong", ref="a.py")
    ev_tool_log = Evidence(EvidenceKind.TOOL_LOG, "the log confirms it", ref="a.py")
    finding = _finding("coverage_gap", "a.py", evidence=(ev_inference, ev_tool_log))
    injection = build_injection([finding], Config())
    assert "we suspect this is wrong" not in injection.text
    assert "Settles it: the log confirms it" in injection.text


def test_no_settles_it_line_when_only_inference_evidence_present():
    ev_inference = Evidence(EvidenceKind.INFERENCE, "we suspect this is wrong", ref="a.py")
    finding = _finding("coverage_gap", "a.py", evidence=(ev_inference,))
    injection = build_injection([finding], Config())
    assert "Settles it:" not in injection.text
    assert "we suspect this is wrong" not in injection.text


# ---------------------------------------------------------------------------
# Injection.__bool__, to_dict, subjects deduplication.
# ---------------------------------------------------------------------------


def test_injection_bool_true_when_it_has_text():
    finding = _finding("coverage_gap", "a.py")
    injection = build_injection([finding], Config())
    assert bool(injection) is True


def test_injection_to_dict_shape():
    finding = _finding("coverage_gap", "a.py")
    injection = build_injection([finding], Config())
    data = injection.to_dict()
    assert set(data) == {"text", "subjects", "reason", "withheld", "findings"}
    assert data["subjects"] == ["a.py"]
    assert data["withheld"] == 0
    assert len(data["findings"]) == 1


def test_subjects_deduplicated_across_findings():
    f1 = _finding("coverage_gap", "same.py", turn=1)
    f2 = _finding("staleness", "same.py", turn=2)
    injection = build_injection([f1, f2], Config())
    assert injection.subjects == ("same.py",)
