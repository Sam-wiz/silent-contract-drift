"""Tests for adrift.detectors.staleness.

Two independent, both-provable ways a session's picture of a file goes stale
(Project Context.md §4): self-inflicted (written after last read, never
re-read) and external (mtime moved past the read). Both are injectable.
"""

from __future__ import annotations

from adrift.detectors import staleness
from adrift.fsindex import InMemoryFileSystem
from helpers import edit, make_ctx, make_session, read, user

CONTENT = "print(1)\n" * 10


# ---------------------------------------------------------------------------
# self-inflicted
# ---------------------------------------------------------------------------


def test_self_write_never_reread_is_a_finding():
    session = make_session(
        user("edit a.py"),
        read("a.py"),
        edit("a.py", "print(1)", "print(2)"),
    )
    ctx = make_ctx(session, files={"a.py": CONTENT})
    findings = staleness.run(ctx)

    assert len(findings) == 1
    assert findings[0].subject == "a.py"
    assert findings[0].injectable is True
    assert findings[0].meta["kind"] == "self_write"


def test_read_write_reread_no_finding():
    session = make_session(
        user("edit a.py"),
        read("a.py"),
        edit("a.py", "print(1)", "print(2)"),
        read("a.py"),
    )
    ctx = make_ctx(session, files={"a.py": CONTENT})
    assert staleness.run(ctx) == []


# ---------------------------------------------------------------------------
# external change
# ---------------------------------------------------------------------------


def test_external_change_newer_mtime_is_a_finding():
    session = make_session(user("check a.py"), read("a.py", ts=100.0))
    ctx = make_ctx(session, files={"a.py": CONTENT}, mtimes={"a.py": 200.0})
    findings = staleness.run(ctx)

    assert len(findings) == 1
    assert findings[0].subject == "a.py"
    assert findings[0].injectable is True
    assert findings[0].meta["kind"] == "external_change"
    assert findings[0].meta == {"kind": "external_change", "read_ts": 100.0, "mtime": 200.0}


def test_external_change_older_mtime_no_finding():
    session = make_session(user("check a.py"), read("a.py", ts=100.0))
    ctx = make_ctx(session, files={"a.py": CONTENT}, mtimes={"a.py": 50.0})
    assert staleness.run(ctx) == []


def test_missing_ts_produces_no_external_finding():
    # No timestamp on the read means we cannot prove the file moved after it.
    session = make_session(user("check a.py"), read("a.py"))
    ctx = make_ctx(session, files={"a.py": CONTENT}, mtimes={"a.py": 999999.0})
    assert staleness.run(ctx) == []


# ---------------------------------------------------------------------------
# never read
# ---------------------------------------------------------------------------


def test_file_never_read_produces_no_finding():
    session = make_session(user("check a.py"), edit("a.py", "print(1)", "print(2)"))
    ctx = make_ctx(session, files={"a.py": CONTENT}, mtimes={"a.py": 999999.0})
    assert staleness.run(ctx) == []


# ---------------------------------------------------------------------------
# fs precedence
# ---------------------------------------------------------------------------


def test_fs_mtime_takes_precedence_over_index_stats():
    fs = InMemoryFileSystem(contents={"a.py": CONTENT}, mtimes={"a.py": 500.0})
    session = make_session(user("check a.py"), read("a.py", ts=100.0))
    ctx = make_ctx(session, files={"a.py": CONTENT}, mtimes={"a.py": 50.0}, fs=fs)
    findings = staleness.run(ctx)

    # The index says mtime 50 (older than the read, no finding); fs says 500
    # (newer). fs must win, or a real filesystem snapshot would never matter.
    assert len(findings) == 1
    assert findings[0].meta["mtime"] == 500.0


# ---------------------------------------------------------------------------
# self_write and external_change are mutually exclusive
# ---------------------------------------------------------------------------


def test_self_write_takes_precedence_over_external_change():
    # The write is self-inflicted staleness; the detector `continue`s past the
    # external-change check for the same path rather than reporting both.
    fs = InMemoryFileSystem(contents={"a.py": CONTENT}, mtimes={"a.py": 99999.0})
    session = make_session(
        user("edit a.py"),
        read("a.py", ts=100.0),
        edit("a.py", "print(1)", "print(2)"),
    )
    ctx = make_ctx(session, files={"a.py": CONTENT}, fs=fs)
    findings = staleness.run(ctx)

    assert len(findings) == 1
    assert findings[0].meta["kind"] == "self_write"
