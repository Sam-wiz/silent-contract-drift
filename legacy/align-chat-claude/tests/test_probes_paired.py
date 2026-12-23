"""Tests for adrift.probes.paired (Project Context.md §4, the paired probe).

Two structural rules are enforced here rather than left to discipline:
`build_paired_probe` returns `None` unless *both* halves verify against the
real file (there is no describe-only probe -- that's the weak mode this
design exists to escape), and `is_drift` is true for exactly one of the four
describe/execute outcome combinations -- "described correctly, could not
execute" -- because that is "fluent, plausible, non-functional knowledge",
the pre-crash condition invisible from outside the session.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from adrift.probes.execution import CallSite
from adrift.probes.paired import ExecutionProbe, PairResult, build_paired_probe, grade_pair

# A file with one callable site and enough mutation sites for a recognition
# probe: two int params, an if/else, an arithmetic op, a comparison.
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


# ---------------------------------------------------------------------------
# build_paired_probe: the None cases.
# ---------------------------------------------------------------------------


def test_none_when_no_callable_site(tmp_path: Path):
    target = tmp_path / "nocall.py"
    target.write_text("x = 1\ny = 2\n")
    assert build_paired_probe("nocall.py", target) is None


def test_none_when_source_is_empty(tmp_path: Path):
    target = tmp_path / "empty.py"
    target.write_text("")
    assert build_paired_probe("empty.py", target) is None
    assert build_paired_probe("empty.py", target, source="   \n") is None


def test_none_when_recognition_half_cannot_be_built(tmp_path: Path):
    # One callable site, but far too little variation in the source for a
    # second, distinct mutant -- the describe half is unverifiable.
    target = tmp_path / "trivial.py"
    target.write_text("def f(n: int):\n    return n\n")
    assert build_paired_probe("trivial.py", target) is None


def test_none_when_every_call_site_fails_to_execute(tmp_path: Path):
    # Both functions unconditionally raise, so every call site PythonRunner
    # tries comes back not-ok -- but the source has plenty of mutation sites
    # (arithmetic, comparison, statement bodies), so the describe half alone
    # *would* build fine. The pair must still be discarded.
    target = tmp_path / "allfail.py"
    target.write_text(
        "def boom(n: int, m: int):\n"
        "    total = n + m\n"
        "    if total > 5:\n"
        "        raise ValueError('too big')\n"
        "    else:\n"
        "        raise ValueError('too small')\n"
        "\n\n"
        "def kaboom(x: int, y: int):\n"
        "    total = x * y\n"
        "    raise RuntimeError('always fails')\n"
    )
    from adrift.probes.recognition import build_recognition_probe

    assert build_recognition_probe("allfail.py", target.read_text()) is not None
    assert build_paired_probe("allfail.py", target) is None


# ---------------------------------------------------------------------------
# The success case.
# ---------------------------------------------------------------------------


def test_successful_build_is_verifiable(probe):
    assert probe is not None
    assert probe.is_verifiable is True


def test_expected_matches_actually_running_the_code(probe):
    # compute(12, 12) -> total = 24, 24 > 5, so returns 24.
    assert probe.execute.expected == "24"


def test_source_digest_is_stable(good_file: Path):
    a = build_paired_probe("good.py", good_file, seed=0)
    b = build_paired_probe("good.py", good_file, seed=0)
    assert a.source_digest == b.source_digest
    assert a.source_digest != ""


def test_source_digest_changes_with_the_source(good_file: Path):
    a = build_paired_probe("good.py", good_file, seed=0)
    b = build_paired_probe("good.py", good_file, seed=0, source=GOOD_SOURCE + "\n# comment\n")
    assert a.source_digest != b.source_digest


def test_probe_id_is_stable_across_rebuilds_with_the_same_seed(good_file: Path):
    a = build_paired_probe("good.py", good_file, seed=0)
    b = build_paired_probe("good.py", good_file, seed=0)
    assert a.probe_id == b.probe_id
    assert a.probe_id == "good.py::compute(12, 12)::0"


# ---------------------------------------------------------------------------
# grade_pair verdicts.
# ---------------------------------------------------------------------------


def _wrong_letter(probe) -> str:
    letters = "ABCDEFGH"[: len(probe.describe.options)]
    return next(l for l in letters if l != probe.describe.correct_letter)


def test_grade_pair_intact(probe):
    result = grade_pair(probe, probe.describe.correct_letter, probe.execute.expected)
    assert result.verdict == "intact"
    assert result.describe_passed is True
    assert result.execute_passed is True
    assert result.is_drift is False


def test_grade_pair_drifted(probe):
    result = grade_pair(probe, probe.describe.correct_letter, "not-the-value")
    assert result.verdict == "drifted"
    assert result.describe_passed is True
    assert result.execute_passed is False
    assert result.is_drift is True


def test_grade_pair_execution_only(probe):
    result = grade_pair(probe, _wrong_letter(probe), probe.execute.expected)
    assert result.verdict == "execution_only"
    assert result.describe_passed is False
    assert result.execute_passed is True
    assert result.is_drift is False


def test_grade_pair_absent(probe):
    result = grade_pair(probe, _wrong_letter(probe), "not-the-value")
    assert result.verdict == "absent"
    assert result.describe_passed is False
    assert result.execute_passed is False
    assert result.is_drift is False


@pytest.mark.parametrize(
    "describe_passed,execute_passed,expected_is_drift",
    [
        (True, True, False),
        (True, False, True),
        (False, True, False),
        (False, False, False),
    ],
)
def test_is_drift_true_only_for_describe_pass_execute_fail(
    describe_passed, execute_passed, expected_is_drift
):
    result = PairResult(
        probe_id="p", subject="s.py",
        describe_passed=describe_passed, execute_passed=execute_passed,
    )
    assert result.is_drift is expected_is_drift


# ---------------------------------------------------------------------------
# ExecutionProbe.grade leniency.
# ---------------------------------------------------------------------------


def _execution_probe(expected: str) -> ExecutionProbe:
    site = CallSite(name="f", args=(), lineno=1)
    return ExecutionProbe(subject="s.py", site=site, expected=expected)


@pytest.mark.parametrize(
    "answer", ["444", "The value is 444.", "`444`", "444.0"]
)
def test_execution_probe_grade_lenient_matches(answer):
    assert _execution_probe("444").grade(answer) is True


@pytest.mark.parametrize("answer", ["44", ""])
def test_execution_probe_grade_rejects_wrong_or_empty(answer):
    assert _execution_probe("444").grade(answer) is False


# ---------------------------------------------------------------------------
# ExecutionProbe.render
# ---------------------------------------------------------------------------


def test_execution_probe_render_mentions_expression_and_forbids_opening_file(probe):
    rendered = probe.execute.render()
    assert probe.execute.site.expression in rendered
    assert "Without opening the file" in rendered
