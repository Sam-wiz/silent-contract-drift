"""Tests for adrift.detectors.coverage_gap -- the flagship detector.

Coverage gap is declared scope minus actual reads (Project Context.md §4);
this suite is built directly around the origin incident described in §1: the
user says "look at everything in the SDK" and the agent never opens
`scoring.py`. Everything this detector says is settled by the tool log, so
every finding it produces is injectable (§2, §6.5).
"""

from __future__ import annotations

from adrift.config import Config
from adrift.detectors import coverage_gap
from adrift.events import EventKind
from adrift.findings import EvidenceKind, Verdict
from helpers import bash, edit, make_ctx, make_session, read, user

SDK_FILES = {
    "src/sdk/scoring.py": "def score(x):\n    return x * 2\n" * 5,
    "src/sdk/client.py": "class Client:\n    pass\n" * 5,
}


# ---------------------------------------------------------------------------
# the origin incident
# ---------------------------------------------------------------------------


def test_origin_incident_scoring_py_never_opened():
    session = make_session(
        user("Look at everything in the SDK to understand how scoring works."),
        read("src/sdk/client.py"),
    )
    ctx = make_ctx(session, files=SDK_FILES)
    findings = coverage_gap.run(ctx)

    assert len(findings) == 1
    finding = findings[0]
    assert finding.subject == "src/sdk/scoring.py"
    assert finding.injectable is True
    assert finding.verdict is Verdict.FAIL


def test_agent_reads_everything_zero_findings():
    session = make_session(
        user("Look at everything in the SDK to understand how scoring works."),
        read("src/sdk/scoring.py"),
        read("src/sdk/client.py"),
    )
    ctx = make_ctx(session, files=SDK_FILES)
    assert coverage_gap.run(ctx) == []


# ---------------------------------------------------------------------------
# partial vs. never
# ---------------------------------------------------------------------------


def test_partial_read_via_offset_and_limit_is_distinguished_from_never():
    session = make_session(
        user("Look at everything in the SDK to understand how scoring works."),
        read("src/sdk/scoring.py", offset=1, limit=10),
        read("src/sdk/client.py"),
    )
    ctx = make_ctx(session, files=SDK_FILES)
    findings = coverage_gap.run(ctx)

    assert len(findings) == 1
    assert findings[0].meta["partial"] is True
    assert "only ever opened partially" in findings[0].message
    assert "never opened" not in findings[0].message


def test_never_opened_message_differs_from_partial_message():
    session = make_session(
        user("Look at everything in the SDK to understand how scoring works."),
        read("src/sdk/client.py"),
    )
    ctx = make_ctx(session, files=SDK_FILES)
    findings = coverage_gap.run(ctx)

    assert findings[0].meta["partial"] is False
    assert "never opened" in findings[0].message
    assert "only ever opened partially" not in findings[0].message


def test_partial_read_via_bash_grep_is_flagged_partial():
    session = make_session(
        user("Look at everything in the SDK to understand how scoring works."),
        bash("grep -n TODO src/sdk/scoring.py"),
        read("src/sdk/client.py"),
    )
    ctx = make_ctx(session, files=SDK_FILES)
    findings = coverage_gap.run(ctx)

    assert len(findings) == 1
    assert findings[0].subject == "src/sdk/scoring.py"
    assert findings[0].meta["partial"] is True


def test_cat_via_bash_counts_as_a_full_read():
    # §5(c): an unattended `cat scoring.py` satisfies a naive coverage check,
    # and it must actually satisfy the real one -- this is not the mechanical
    # layer's false-positive surface, it's its whole point.
    session = make_session(
        user("Look at everything in the SDK to understand how scoring works."),
        bash("cat src/sdk/scoring.py"),
        read("src/sdk/client.py"),
    )
    ctx = make_ctx(session, files=SDK_FILES)
    assert coverage_gap.run(ctx) == []


# ---------------------------------------------------------------------------
# excused and unbounded scopes
# ---------------------------------------------------------------------------


def test_excused_file_below_min_informative_bytes_never_reported():
    files = dict(SDK_FILES)
    files["src/sdk/tiny.py"] = "x"  # 1 byte, well under the 64-byte default
    session = make_session(
        user("Look at everything in the SDK to understand how scoring works."),
        read("src/sdk/scoring.py"),
        read("src/sdk/client.py"),
    )
    ctx = make_ctx(session, files=files)
    assert coverage_gap.run(ctx) == []


def test_unbounded_declaration_produces_no_findings():
    session = make_session(user("Look at everything in the SDK."))
    ctx = make_ctx(session, files=SDK_FILES, config=Config(max_scope_files=1))

    assert any(d.unbounded for d in ctx.declarations)
    assert coverage_gap.run(ctx) == []


# ---------------------------------------------------------------------------
# turns elapsed
# ---------------------------------------------------------------------------


def test_turns_elapsed_is_turn_count_minus_declared_turn():
    session = make_session(
        user("Please look at everything in the SDK."),
        user("ok next"),
        user("continue"),
        user("still going"),
        user("wrap up"),
    )
    ctx = make_ctx(session, files={"src/sdk/scoring.py": SDK_FILES["src/sdk/scoring.py"]})
    findings = coverage_gap.run(ctx)

    assert session.turn_count == 5
    assert findings[0].meta["declared_turn"] == 1
    assert findings[0].meta["turns_elapsed"] == 4


# ---------------------------------------------------------------------------
# meta
# ---------------------------------------------------------------------------


def test_meta_fields_for_never_opened_and_modified():
    session = make_session(
        user("Look at everything in the SDK to understand how scoring works."),
        edit("src/sdk/scoring.py", "old", "new"),
        read("src/sdk/client.py"),
    )
    ctx = make_ctx(session, files=SDK_FILES)
    finding = coverage_gap.run(ctx)[0]

    assert finding.meta == {
        "rule": "universal",
        "target": "src/sdk",
        "partial": False,
        "turns_elapsed": 0,
        "declared_turn": 1,
        "scope_size": 2,
        "modified_without_reading": True,
        "first_read_seq": None,
    }


def test_meta_first_read_seq_set_for_partial_read():
    session = make_session(
        user("Look at everything in the SDK to understand how scoring works."),
        read("src/sdk/scoring.py", offset=1, limit=10),
        read("src/sdk/client.py"),
    )
    ctx = make_ctx(session, files=SDK_FILES)
    finding = coverage_gap.run(ctx)[0]

    partial_read_seq = next(
        e.seq for e in session.events
        if e.kind is EventKind.TOOL_USE and "src/sdk/scoring.py" in e.paths
    )
    assert finding.meta["first_read_seq"] == partial_read_seq


# ---------------------------------------------------------------------------
# evidence
# ---------------------------------------------------------------------------


def test_evidence_is_instruction_inference_tool_log_in_order():
    sentence = "Look at everything in the SDK to understand how scoring works."
    session = make_session(user(sentence), read("src/sdk/client.py"))
    ctx = make_ctx(session, files=SDK_FILES)
    finding = coverage_gap.run(ctx)[0]

    assert [e.kind for e in finding.evidence] == [
        EvidenceKind.INSTRUCTION, EvidenceKind.INFERENCE, EvidenceKind.TOOL_LOG,
    ]
    assert len(finding.evidence) == 3
    assert repr(sentence) in finding.evidence[0].detail


# ---------------------------------------------------------------------------
# confidence is inherited from the scope declaration tier
# ---------------------------------------------------------------------------


def test_confidence_is_inherited_from_declaration_tier():
    files = {
        "src/sdk/scoring.py": "x" * 100,
        "src/api/gateway.py": "y" * 100,
        "src/util/helpers.py": "z" * 100,
    }
    session = make_session(user(
        "Please read src/sdk/scoring.py. Also read src/api/ in full. "
        "And take a look at the util module too."
    ))
    ctx = make_ctx(session, files=files)
    findings = {f.subject: f for f in coverage_gap.run(ctx)}

    assert findings["src/sdk/scoring.py"].confidence == "explicit"
    assert findings["src/api/gateway.py"].confidence == "direct"
    assert findings["src/util/helpers.py"].confidence == "inferred"


# ---------------------------------------------------------------------------
# deduplication
# ---------------------------------------------------------------------------


def test_same_file_declared_twice_is_reported_once():
    session = make_session(
        user("Look at everything in the SDK to understand how scoring works."),
        user("Please look at everything in the SDK again before you finish."),
    )
    ctx = make_ctx(session, files=SDK_FILES)
    findings = coverage_gap.run(ctx)

    assert len(ctx.declarations) == 2
    assert sorted(f.subject for f in findings) == [
        "src/sdk/client.py", "src/sdk/scoring.py",
    ]
    # Reported off the earliest declaration, not the repeated one.
    assert all(f.turn == 1 for f in findings)
