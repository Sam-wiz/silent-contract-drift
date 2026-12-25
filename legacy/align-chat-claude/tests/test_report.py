"""Tests for adrift.report (Project Context.md §7, anti-goals: "No dashboard"
and "No efficiency score").

The report's whole shape is the product: corrections (settled by evidence)
split from observations (softer, inference-based). `test_report_never_emits_a_score`
is the direct enforcement of §7 -- nothing in this module may compute or print
a ratio, a percentage-grade, or a number that could be mistaken for a verdict
on the developer.
"""

from __future__ import annotations

import re

from adrift.findings import Evidence, EvidenceKind, Finding, FindingSet, Verdict
from adrift.probes.paired import PairResult
from adrift.report import render_markdown, render_text
from adrift.scope import Confidence, ScopeDeclaration, ScopeRule


def _correction(subject="a.py", message="a.py never opened"):
    return Finding(
        detector="coverage_gap", verdict=Verdict.FAIL, subject=subject, message=message,
        injectable=True, evidence=(Evidence(EvidenceKind.TOOL_LOG, "log shows it", ref=subject),),
    )


def _observation(subject="b.py", message="mentioned but no code"):
    return Finding(detector="dangling_requirement", verdict=Verdict.FAIL, subject=subject,
                    message=message, injectable=False)


# ---------------------------------------------------------------------------
# render_markdown: corrections vs observations split.
# ---------------------------------------------------------------------------


def test_render_markdown_splits_corrections_from_observations():
    fs = FindingSet.of([_correction(), _observation()])
    markdown = render_markdown(fs)
    assert "## Corrections" in markdown
    assert "## Observations" in markdown
    corrections_section = markdown.split("## Observations")[0]
    observations_section = markdown.split("## Observations")[1]
    assert "a.py never opened" in corrections_section
    assert "mentioned but no code" not in corrections_section
    assert "mentioned but no code" in observations_section


def test_render_markdown_empty_findings_message():
    empty = FindingSet.of([])
    markdown = render_markdown(empty)
    assert "Nothing in this session is provably wrong from the tool log." in markdown
    assert "None." in markdown


def test_render_markdown_corrections_only_no_observations():
    fs = FindingSet.of([_correction()])
    markdown = render_markdown(fs)
    assert "Nothing in this session is provably wrong" not in markdown
    assert "None." in markdown  # the observations section is still empty


# ---------------------------------------------------------------------------
# Declared-scope table.
# ---------------------------------------------------------------------------


def test_declared_scope_table_renders_one_row_per_declaration():
    fs = FindingSet.of([])
    decl_a = ScopeDeclaration(
        turn=1, seq=0, rule=ScopeRule.EXPLICIT_DIR, confidence=Confidence.DIRECT,
        trigger="src/", evidence="x", target="src", files=frozenset({"src/a.py", "src/b.py"}),
    )
    decl_b = ScopeDeclaration(
        turn=2, seq=1, rule=ScopeRule.EXPLICIT_PATH, confidence=Confidence.EXPLICIT,
        trigger="c.py", evidence="y", target="c.py", files=frozenset({"c.py"}),
    )
    markdown = render_markdown(fs, declarations=[decl_a, decl_b])
    lines = markdown.splitlines()
    header_index = lines.index("| turn | rule | confidence | resolved to | files | excused |")
    separator_index = header_index + 1
    assert lines[separator_index] == "|---|---|---|---|---|---|"
    data_rows = lines[separator_index + 1 : separator_index + 3]
    assert len(data_rows) == 2
    assert "`src`" in data_rows[0]
    assert "2" in data_rows[0]  # two files


def test_declared_scope_shows_unbounded_for_unbounded_declarations():
    fs = FindingSet.of([])
    decl_unbounded = ScopeDeclaration(
        turn=1, seq=0, rule=ScopeRule.UNIVERSAL, confidence=Confidence.DIRECT,
        trigger="everything", evidence="y", target=".", unbounded=True,
    )
    markdown = render_markdown(fs, declarations=[decl_unbounded])
    assert "unbounded" in markdown


def test_no_declared_scope_section_when_no_declarations():
    fs = FindingSet.of([])
    markdown = render_markdown(fs, declarations=[])
    assert "## Declared scope" not in markdown


# ---------------------------------------------------------------------------
# Probe section: the four verdict phrasings.
# ---------------------------------------------------------------------------


def test_probe_section_renders_the_four_verdict_phrasings():
    fs = FindingSet.of([])
    r_intact = PairResult(probe_id="1", subject="intact.py", describe_passed=True, execute_passed=True)
    r_drift = PairResult(probe_id="2", subject="drift.py", describe_passed=True, execute_passed=False)
    r_execonly = PairResult(probe_id="3", subject="execonly.py", describe_passed=False, execute_passed=True)
    r_absent = PairResult(probe_id="4", subject="absent.py", describe_passed=False, execute_passed=False)

    markdown = render_markdown(fs, probe_results=[r_intact, r_drift, r_execonly, r_absent])

    assert "## Probes" in markdown
    assert "`intact.py`: described and executed correctly" in markdown
    assert (
        "`drift.py`: described correctly, could not execute against it "
        "— fluent but non-functional knowledge" in markdown
    )
    assert "`execonly.py`: executed correctly despite a wrong description" in markdown
    assert "`absent.py`: neither description nor execution held up" in markdown


def test_no_probes_section_when_no_probe_results():
    fs = FindingSet.of([])
    markdown = render_markdown(fs, probe_results=[])
    assert "## Probes" not in markdown


# ---------------------------------------------------------------------------
# render_text: "!" corrections, "?" observations.
# ---------------------------------------------------------------------------


def test_render_text_prefixes_corrections_and_observations():
    fs = FindingSet.of([_correction(), _observation()])
    text = render_text(fs)
    lines = text.splitlines()
    assert lines[0] == "! a.py: a.py never opened"
    assert lines[1] == "? b.py: mentioned but no code"


def test_render_text_empty_is_nothing_to_report():
    assert render_text(FindingSet.of([])) == "adrift: nothing to report."


# ---------------------------------------------------------------------------
# The anti-goal: never a score.
# ---------------------------------------------------------------------------


def test_report_never_emits_a_score():
    """Project Context.md §7: "No efficiency score." Nothing rendered here may
    contain a percentage-style grade, a "score:" label, an "x/100" ratio, or
    the word "rating" -- any of which would read as a verdict on the developer.
    """
    corrections = [_correction(subject=f"file{i}.py", message=f"file{i}.py was never opened") for i in range(3)]
    observations = [_observation(subject=f"obs{i}.py", message=f"obs{i}.py might be dangling") for i in range(3)]
    fs = FindingSet.of(corrections + observations)

    decl = ScopeDeclaration(
        turn=1, seq=0, rule=ScopeRule.EXPLICIT_DIR, confidence=Confidence.DIRECT,
        trigger="src/", evidence="x", target="src", files=frozenset({"src/a.py", "src/b.py", "src/c.py"}),
    )
    probe_results = [
        PairResult(probe_id="1", subject="p1.py", describe_passed=True, execute_passed=True),
        PairResult(probe_id="2", subject="p2.py", describe_passed=True, execute_passed=False),
    ]

    markdown = render_markdown(fs, declarations=[decl], probe_results=probe_results)
    text = render_text(fs)

    for rendered in (markdown, text):
        assert re.search(r"\d\s*%|%\s*\d", rendered) is None, "percentage-style grade found"
        assert "score:" not in rendered.lower()
        assert "/100" not in rendered
        assert "rating" not in rendered.lower()
