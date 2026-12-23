"""Tests for adrift.detectors.dangling_requirement.

Report-only (Project Context.md §6.5): absence of a keyword is not proof of
absence, so `injectable` is always False here and the rule errs toward
silence -- only sentences with an explicit obligation marker and a
distinctive token signature ever become a `Requirement`.
"""

from __future__ import annotations

from adrift.detectors import dangling_requirement as dr
from helpers import assistant, make_ctx, make_session, user, write


# ---------------------------------------------------------------------------
# extract_requirements
# ---------------------------------------------------------------------------


def test_extract_requirements_picks_up_each_marker():
    session = make_session(user(
        "The API must validate input. It should also log errors. "
        "Never allow empty strings. Always sanitize output. "
        "Make sure to close the connection. Retry at least three times on failure."
    ))
    reqs = dr.extract_requirements(session)
    markers = [r.marker for r in reqs]

    assert markers == ["must", "it should", "never", "always", "make sure", "at least"]


def test_extract_requirements_ignores_short_sentences():
    session = make_session(user("Must fix."))
    assert dr.extract_requirements(session) == []


def test_extract_requirements_ignores_process_obligations():
    session = make_session(user("You must ask me first before deploying anything."))
    assert dr.extract_requirements(session) == []

    session2 = make_session(user("You must let me know before deploying anything."))
    assert dr.extract_requirements(session2) == []


def test_extract_requirements_only_looks_at_user_messages():
    session = make_session(assistant("I must remember to validate the input carefully."))
    assert dr.extract_requirements(session) == []


def test_extract_requirements_stopwords_alone_form_no_requirement():
    # Every word here, including the obligation markers themselves, is in the
    # stopword list, so no distinctive token signature survives.
    session = make_session(user("You must always use the same thing."))
    assert dr.extract_requirements(session) == []


# ---------------------------------------------------------------------------
# run()
# ---------------------------------------------------------------------------


def test_requirement_satisfied_by_written_code_no_finding():
    session = make_session(
        user("The API must validate input."),
        write("src/api.py", "def validate_input(data):\n    return bool(data)\n"),
    )
    ctx = make_ctx(session, files={"src/api.py": 100})
    assert dr.run(ctx) == []


def test_requirement_with_no_trace_is_a_finding():
    session = make_session(
        user("The system must apply backoff_multiplier correctly."),
        write("src/client.py", "def call():\n    return True\n"),
    )
    ctx = make_ctx(session, files={"src/client.py": 100, "tests/test_x9.py": 60})
    findings = dr.run(ctx)

    assert len(findings) == 1
    assert findings[0].injectable is False


def test_snake_case_requirement_satisfied_by_camel_case_code():
    session = make_session(
        user("The client must respect max_retries when retrying calls."),
        write("src/client.py", "def call():\n    maxRetries = 3\n    return maxRetries\n"),
    )
    ctx = make_ctx(session, files={"src/client.py": 100})
    assert dr.run(ctx) == []


def test_requirement_satisfied_only_by_test_file_content():
    session = make_session(
        user("The system must apply backoff_multiplier correctly."),
        write("src/client.py", "def call():\n    return True\n"),
    )
    # Without a filesystem to read from, the test file's *content* is
    # invisible -- only its path can contribute tokens -- so the requirement
    # is still dangling.
    files_no_fs = {"src/client.py": 50, "tests/test_x9.py": 60}
    ctx_no_fs = make_ctx(session, files=files_no_fs)
    assert len(dr.run(ctx_no_fs)) == 1

    # With a filesystem, the test's content is searched too, and it mentions
    # the requirement's token, so the requirement is satisfied.
    files_with_fs = {
        "src/client.py": "def call():\n    return True\n",
        "tests/test_x9.py": "def test_x9():\n    assert backoff_multiplier(1) == 2\n",
    }
    ctx_with_fs = make_ctx(session, files=files_with_fs)
    assert dr.run(ctx_with_fs) == []
