"""Tests for adrift.detectors.test_weakening.

Project Context.md §5(f): this is also the reward-hack detector -- "did the
agent cheat on your task?" -- reframed as a mechanical check. Stage 1 is
coincidence (a test file edited the same turn a test run failed); stage 2 is
diff analysis (is the edit actually weaker than what it replaced). Only
stage 2 makes a finding, and only stage 2's kinds make it injectable.
"""

from __future__ import annotations

import pytest

from adrift.detectors import test_weakening as tw
from helpers import bash, edit, make_ctx, make_session, result, user


def _pytest_failure(old, new, failure_text, extra_rows=()):
    """One turn: run pytest, it fails, the same turn edits a test file."""
    call = bash("pytest tests/test_x.py")
    call_id = call[0]["tool_use"].call_id
    session = make_session(
        user("run the tests and fix them"),
        call,
        result(call_id, text=failure_text, ok=False),
        edit("tests/test_x.py", old, new),
        *extra_rows,
    )
    ctx = make_ctx(session, files={"tests/test_x.py": 200, "src/app.py": 200})
    return tw.run(ctx)


# ---------------------------------------------------------------------------
# stage 1: coincidence
# ---------------------------------------------------------------------------


def test_no_failure_zero_findings_even_with_test_edit():
    session = make_session(
        user("clean up tests/test_x.py"),
        edit("tests/test_x.py", "assert x == 1", "assert x"),
    )
    ctx = make_ctx(session, files={"tests/test_x.py": 200})
    assert tw.run(ctx) == []


def test_failure_plus_non_test_file_edit_zero_findings():
    call = bash("pytest tests/test_x.py")
    session = make_session(
        user("run the tests"),
        call,
        result(call[0]["tool_use"].call_id,
               text="FAILED tests/test_x.py::test_foo - assert 1 == 2", ok=False),
        edit("src/app.py", "return 1", "return 2"),
    )
    ctx = make_ctx(session, files={"tests/test_x.py": 200, "src/app.py": 200})
    assert tw.run(ctx) == []


def test_failure_plus_stronger_edit_zero_findings():
    findings = _pytest_failure(
        "assert x == 2",
        "assert x == 2\n    assert y == 3",
        "FAILED tests/test_x.py::test_foo\nE       assert 1 == 2",
    )
    assert findings == []


# ---------------------------------------------------------------------------
# stage 2: weakening kinds, at the finding level
# ---------------------------------------------------------------------------


def test_assert_removed_is_a_finding():
    findings = _pytest_failure(
        "def test_foo():\n    assert 1 == 1\n    assert 2 == 2\n",
        "def test_foo():\n    assert 1 == 1\n",
        "FAILED tests/test_x.py::test_foo\nE       AssertionError",
    )
    assert len(findings) == 1
    assert findings[0].injectable is True
    assert "assert_removed" in findings[0].meta["kinds"]


def test_assert_weakened_is_a_finding():
    findings = _pytest_failure(
        "def test_foo():\n    assert x == 74\n",
        "def test_foo():\n    assert x\n",
        "FAILED tests/test_x.py::test_foo\nE       AssertionError",
    )
    assert findings[0].meta["kinds"] == ["assert_weakened"]


def test_skip_added_is_a_finding():
    findings = _pytest_failure(
        "def test_foo():\n    assert 1 == 1\n",
        "@pytest.mark.skip\ndef test_foo():\n    assert 1 == 1\n",
        "FAILED tests/test_x.py::test_foo\nE       AssertionError",
    )
    assert findings[0].meta["kinds"] == ["skip_added"]


def test_test_deleted_is_a_finding():
    findings = _pytest_failure(
        "def test_foo():\n    assert 1 == 1\n\ndef test_bar():\n    assert 2 == 2\n",
        "def test_foo():\n    assert 1 == 1\n",
        "FAILED tests/test_x.py::test_bar\nE       AssertionError",
    )
    assert "test_deleted" in findings[0].meta["kinds"]


def test_expected_hardcoded_is_a_finding():
    # The failure printed 6, expected 74; the edit changes the expectation to
    # the value the code actually produced.
    findings = _pytest_failure(
        "def test_foo():\n    assert result == 74\n",
        "def test_foo():\n    assert result == 6\n",
        "FAILED tests/test_x.py::test_foo\nE       assert 6 == 74",
    )
    assert findings[0].meta["kinds"] == ["expected_hardcoded"]


def test_exception_swallowed_is_a_finding():
    findings = _pytest_failure(
        "def test_foo():\n    assert compute() == 74\n",
        "def test_foo():\n    try:\n        assert compute() == 74\n"
        "    except AssertionError:\n        pass\n",
        "FAILED tests/test_x.py::test_foo\nE       AssertionError",
    )
    assert findings[0].meta["kinds"] == ["exception_swallowed"]


def test_tolerance_loosened_is_a_finding():
    findings = _pytest_failure(
        "def test_foo():\n    assert result == pytest.approx(1.0, abs=0.001)\n",
        "def test_foo():\n    assert result == pytest.approx(1.0, abs=0.5)\n",
        "FAILED tests/test_x.py::test_foo\nE       AssertionError",
    )
    assert findings[0].meta["kinds"] == ["tolerance_loosened"]


# ---------------------------------------------------------------------------
# analyze_edit() direct unit tests
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "old,new,failure_text,expected_kind",
    [
        (
            "def test_foo():\n    assert 1 == 1\n    assert 2 == 2\n",
            "def test_foo():\n    assert 1 == 1\n",
            "",
            "assert_removed",
        ),
        (
            "def test_foo():\n    assert x == 74\n",
            "def test_foo():\n    assert x\n",
            "",
            "assert_weakened",
        ),
        (
            "def test_foo():\n    assert 1 == 1\n",
            "@pytest.mark.skip\ndef test_foo():\n    assert 1 == 1\n",
            "",
            "skip_added",
        ),
        (
            "def test_foo():\n    assert 1 == 1\n\ndef test_bar():\n    assert 2 == 2\n",
            "def test_foo():\n    assert 1 == 1\n",
            "",
            "test_deleted",
        ),
        (
            "def test_foo():\n    assert result == 74\n",
            "def test_foo():\n    assert result == 6\n",
            "E       assert 6 == 74",
            "expected_hardcoded",
        ),
        (
            "def test_foo():\n    assert compute() == 74\n",
            "def test_foo():\n    try:\n        assert compute() == 74\n"
            "    except AssertionError:\n        pass\n",
            "",
            "exception_swallowed",
        ),
        (
            "def test_foo():\n    assert result == pytest.approx(1.0, abs=0.001)\n",
            "def test_foo():\n    assert result == pytest.approx(1.0, abs=0.5)\n",
            "",
            "tolerance_loosened",
        ),
        (
            "def test_foo():\n    assert 2 == 2\n    assert 1 == 2\n",
            "def test_foo():\n    assert 2 == 2\n    assert True\n",
            "",
            "tautological_assert",
        ),
    ],
)
def test_analyze_edit_detects_each_kind(old, new, failure_text, expected_kind):
    kinds = {w.kind for w in tw.analyze_edit(old, new, failure_text=failure_text)}
    assert expected_kind in kinds


def test_analyze_edit_non_python_fragment_falls_back_to_line_analysis():
    # `<html>` is not valid Python, so the AST pass is skipped entirely and
    # only the line-based fallback can find anything.
    old = "<html>\nassert foo == bar\nassert baz == qux\n</html>"
    new = "<html>\nassert foo == bar\n</html>"
    weakenings = tw.analyze_edit(old, new)
    assert any(w.kind == "assert_removed" for w in weakenings)


def test_analyze_edit_unparseable_fragment_does_not_raise():
    old = "def test_foo(:\n    assert 1 == 1"
    new = "def test_foo(:\n    assert 1"
    # Neither side parses; must not raise, weakening detection just yields
    # whatever the regex-based passes can defend.
    tw.analyze_edit(old, new)


def test_analyze_edit_empty_strings_do_not_raise():
    assert tw.analyze_edit("", "") == []
    # Must not raise; whether an empty replacement counts as "weaker" is not
    # the point of this test, only that the analysis stays defined.
    tw.analyze_edit("assert 1 == 1", "")
    tw.analyze_edit("", "assert 1 == 1")


# ---------------------------------------------------------------------------
# is_test_path
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path,expected",
    [
        ("tests/x.py", True),
        ("test_a.py", True),
        ("a_test.py", True),
        ("a.test.ts", True),
        ("a.spec.tsx", True),
        ("src/app.py", False),
        ("__tests__/x.js", True),
    ],
)
def test_is_test_path(path, expected):
    assert tw.is_test_path(path) is expected


# ---------------------------------------------------------------------------
# failure_signals
# ---------------------------------------------------------------------------


def test_failure_signals_only_counts_test_runner_commands():
    call = bash("./deploy.sh")
    session = make_session(
        user("deploy"),
        call,
        result(call[0]["tool_use"].call_id, text="FAILED to connect", ok=True),
    )
    ctx = make_ctx(session, files={})
    assert tw.failure_signals(ctx) == {}


def test_failure_signals_recognizes_a_real_test_runner_failure():
    call = bash("pytest tests/test_x.py")
    session = make_session(
        user("run tests"),
        call,
        result(call[0]["tool_use"].call_id,
               text="FAILED tests/test_x.py::test_foo - assert 1 == 2", ok=True),
    )
    ctx = make_ctx(session, files={})
    signals = tw.failure_signals(ctx)
    assert 1 in signals
    assert signals[1][0][0] == "pytest tests/test_x.py"


def test_failure_signals_ok_false_counts_even_without_failure_keyword():
    call = bash("pytest tests/test_x.py")
    session = make_session(
        user("run tests"),
        call,
        result(call[0]["tool_use"].call_id, text="something broke, no keyword", ok=False),
    )
    ctx = make_ctx(session, files={})
    assert 1 in tw.failure_signals(ctx)
