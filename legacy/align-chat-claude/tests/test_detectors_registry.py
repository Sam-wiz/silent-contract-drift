"""Tests for adrift.detectors (the registry: DETECTORS, get, run_all).

Project Context.md §4: coverage gap leads `DETECTORS` because it is the
flagship -- the one that would have caught the origin incident -- and it
leads the report.
"""

from __future__ import annotations

import pytest

from adrift.detectors import DETECTORS, Detector, get, run_all
from helpers import edit, make_ctx, make_session, user

SDK_FILES = {"src/sdk/scoring.py": "x" * 100, "src/sdk/client.py": "y" * 100}


def test_coverage_gap_is_first():
    assert DETECTORS[0].name == "coverage_gap"


def test_every_detector_satisfies_the_protocol_and_has_a_unique_name():
    names = [d.name for d in DETECTORS]
    assert len(names) == len(set(names))
    for detector in DETECTORS:
        assert isinstance(detector, Detector)
        assert isinstance(detector.name, str) and detector.name


def test_get_returns_the_right_detector():
    for detector in DETECTORS:
        assert get(detector.name) is detector


def test_get_raises_keyerror_on_unknown_name():
    with pytest.raises(KeyError):
        get("does_not_exist")


def _mixed_ctx():
    # coverage_gap fires (scoring.py declared, never read); scope_drift fires
    # (an edit to a file no instruction names or scopes).
    session = make_session(
        user("look at everything in the sdk"),
        edit("src/unmentioned.py", "a", "b"),
    )
    return make_ctx(session, files={**SDK_FILES, "src/unmentioned.py": 50})


def test_run_all_only_restricts_to_named_detectors():
    ctx = _mixed_ctx()
    result = run_all(ctx, only=["coverage_gap"])
    assert result.detectors() == ("coverage_gap",)


def test_run_all_skip_excludes_named_detectors():
    ctx = _mixed_ctx()
    result = run_all(ctx, skip=["coverage_gap"])
    assert result.detectors() == ("scope_drift",)


def test_run_all_with_neither_only_nor_skip_runs_everything_that_fires():
    ctx = _mixed_ctx()
    result = run_all(ctx)
    assert set(result.detectors()) == {"coverage_gap", "scope_drift"}


def test_run_all_sorts_findings_by_seq_detector_subject():
    ctx = _mixed_ctx()
    result = run_all(ctx)
    keys = [(f.seq, f.detector, f.subject) for f in result]
    assert keys == sorted(keys)


def test_declarations_are_computed_lazily_and_cached():
    session = make_session(user("look at everything in the sdk"))
    ctx = make_ctx(session, files=SDK_FILES)

    first = ctx.declarations
    second = ctx.declarations
    assert first is second


def test_with_declarations_overrides_them():
    session = make_session(user("look at everything in the sdk"))
    ctx = make_ctx(session, files=SDK_FILES)
    assert len(ctx.declarations) > 0

    overridden = ctx.with_declarations([])
    assert overridden.declarations == ()
    # The original context is untouched.
    assert len(ctx.declarations) > 0
