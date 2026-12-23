"""Tests for adrift.detectors.scope_drift.

Report-only (Project Context.md §2): whether an unmentioned file *should*
have been touched is a claim about intent, not something a file read or an
execution result can settle, so every finding here has `injectable=False`.
"""

from __future__ import annotations

from adrift.detectors import scope_drift
from helpers import edit, make_ctx, make_session, read, user, write

FILES = {"src/app.py": "x" * 100, "src/utils.py": "y" * 100}


def test_unmentioned_file_modified_is_a_finding_and_not_injectable():
    session = make_session(user("Fix the login bug."), edit("src/utils.py", "old", "new"))
    ctx = make_ctx(session, files=FILES)
    findings = scope_drift.run(ctx)

    assert len(findings) == 1
    assert findings[0].subject == "src/utils.py"
    assert findings[0].injectable is False


def test_file_under_declared_directory_no_finding():
    session = make_session(
        user("Please look at everything in src/."),
        edit("src/utils.py", "old", "new"),
    )
    ctx = make_ctx(session, files=FILES)
    assert scope_drift.run(ctx) == []


def test_file_whose_basename_is_mentioned_no_finding():
    session = make_session(
        user("Please update utils.py to fix the bug."),
        edit("src/utils.py", "old", "new"),
    )
    ctx = make_ctx(session, files=FILES)
    assert scope_drift.run(ctx) == []


def test_file_whose_stem_is_mentioned_no_finding():
    session = make_session(
        user("Please fix the utils module."),
        edit("src/utils.py", "old", "new"),
    )
    ctx = make_ctx(session, files=FILES)
    assert scope_drift.run(ctx) == []


def test_whole_project_declaration_suppresses_all_findings():
    session = make_session(
        user("Look at everything in the project and fix the bug."),
        edit("src/utils.py", "old", "new"),
    )
    ctx = make_ctx(session, files=FILES)
    assert any(d.target == "." and not d.unbounded for d in ctx.declarations)
    assert scope_drift.run(ctx) == []


def test_created_file_uses_created_verb_and_meta():
    # A creation is only drift when there *is* a declared scope to fall outside
    # of; see test_greenfield_session_reports_no_created_file_as_drift.
    session = make_session(
        user("Read everything in src/, then fix the login bug."),
        write("docs/newfile.py", "print('hi')"),
    )
    ctx = make_ctx(session, files={**FILES, "docs/existing.md": 400})
    findings = scope_drift.run(ctx)

    assert [f.subject for f in findings] == ["docs/newfile.py"]
    assert findings[0].meta["created"] is True
    assert "created" in findings[0].message
    assert "modified" not in findings[0].message


def test_greenfield_session_reports_no_created_file_as_drift():
    """"Build me X" with no files named has no baseline to drift from.

    Authoring a file is not drifting into one. Found by running the detector
    against its own build session, where it reported 49 files the session had
    just written.
    """
    session = make_session(
        user("Build me a JSON parser."),
        write("parser.py", "def parse(): ..."),
        write("helpers.py", "def helper(): ..."),
    )
    ctx = make_ctx(session, files=FILES)

    assert scope_drift.run(ctx) == []


def test_editing_an_unmentioned_existing_file_is_still_drift_in_a_greenfield_session():
    """The suppression covers authorship only, never edits to existing code."""
    session = make_session(
        user("Build me a JSON parser."),
        read("src/legacy.py"),
        edit("src/legacy.py", "old", "new"),
    )
    ctx = make_ctx(session, files={**FILES, "src/legacy.py": 900})
    findings = scope_drift.run(ctx)

    assert [f.subject for f in findings] == ["src/legacy.py"]
    assert findings[0].meta["created"] is False


def test_modified_existing_file_uses_modified_verb_and_meta():
    session = make_session(user("Fix the login bug."), edit("src/utils.py", "old", "new"))
    ctx = make_ctx(session, files=FILES)
    findings = scope_drift.run(ctx)

    assert findings[0].meta["created"] is False
    assert "modified" in findings[0].message
    assert "created" not in findings[0].message


def test_excluded_paths_never_reported():
    files = {"node_modules/pkg/index.js": 100, **FILES}
    session = make_session(user("Fix the login bug."), edit("node_modules/pkg/index.js", "old", "new"))
    ctx = make_ctx(session, files=files)

    assert "node_modules/pkg/index.js" not in ctx.index.files
    assert ctx.config.is_excluded("node_modules/pkg/index.js") is True
    assert scope_drift.run(ctx) == []


def test_reads_never_produce_scope_drift():
    session = make_session(user("Fix the login bug."), read("src/utils.py"))
    ctx = make_ctx(session, files=FILES)
    assert scope_drift.run(ctx) == []
