"""Tests for adrift.scope (Project Context.md §9, §6).

Scope enumeration is called out explicitly as "the crux of the methodology"
(§9, "Known hard part") -- turning `"look at everything in the SDK"` into a
concrete, defensible file set is the whole game. These tests are deliberately
exhaustive: every rule, every confidence tier, negation, exceptions, the
unbounded cap, the excuse policy, and the dedupe/union machinery that sits on
top of a list of declarations.

Fixture tree (sizes chosen so the default `min_informative_bytes=64` excuses
exactly `src/sdk/__init__.py`):

    src/sdk/scoring.py   (500 bytes)
    src/sdk/client.py    (500 bytes)
    src/sdk/__init__.py  ( 10 bytes -> excused)
    src/app.py           (500 bytes)
    tests/test_app.py    (500 bytes)
    docs/guide.md        (500 bytes)
    README.md            (500 bytes)
"""

from __future__ import annotations

import time

import pytest

from adrift.config import Config
from adrift.events import Session, build_events
from adrift.fsindex import FileIndex
from adrift.scope import (
    Confidence,
    ScopeDeclaration,
    ScopeRule,
    _dedupe,
    declared_scope,
    enumerate_scope,
    scope_union,
)

_PATHS = (
    "src/sdk/scoring.py",
    "src/sdk/client.py",
    "src/sdk/__init__.py",
    "src/app.py",
    "tests/test_app.py",
    "docs/guide.md",
    "README.md",
)


@pytest.fixture
def index() -> FileIndex:
    sizes = {p: 500 for p in _PATHS}
    sizes["src/sdk/__init__.py"] = 10
    return FileIndex.from_paths(_PATHS, sizes=sizes)


@pytest.fixture
def cfg() -> Config:
    return Config()


# ---------------------------------------------------------------------------
# ScopeRule.UNIVERSAL
# ---------------------------------------------------------------------------


def test_universal_scoped_to_a_named_directory(index, cfg):
    decls = enumerate_scope("look at everything in the SDK", index, cfg)
    assert len(decls) == 1
    d = decls[0]
    assert d.rule is ScopeRule.UNIVERSAL
    assert d.confidence is Confidence.DIRECT
    assert d.target == "src/sdk"
    assert d.files == frozenset({"src/sdk/scoring.py", "src/sdk/client.py"})
    assert d.excused == frozenset({"src/sdk/__init__.py"})
    assert "src/sdk/__init__.py" not in d.files


def test_bare_everything_targets_the_whole_index_at_inferred_confidence(index, cfg):
    decls = enumerate_scope("look at everything", index, cfg)
    assert len(decls) == 1
    d = decls[0]
    assert d.rule is ScopeRule.UNIVERSAL
    assert d.confidence is Confidence.INFERRED
    assert d.target == "."
    assert d.files == frozenset(_PATHS) - {"src/sdk/__init__.py"}
    assert d.excused == frozenset({"src/sdk/__init__.py"})


# ---------------------------------------------------------------------------
# ScopeRule.EXPLICIT_PATH
# ---------------------------------------------------------------------------


def test_explicit_path_declares_exactly_one_file(index, cfg):
    decls = enumerate_scope("read src/sdk/scoring.py", index, cfg)
    d = decls[0]
    assert d.rule is ScopeRule.EXPLICIT_PATH
    assert d.confidence is Confidence.EXPLICIT
    assert d.target == "src/sdk/scoring.py"
    assert d.files == frozenset({"src/sdk/scoring.py"})


def test_explicit_path_masks_the_directory_name_it_contains(index, cfg):
    # "read src/sdk/scoring.py" must not *also* fire NAMED_COMPONENT on "sdk"
    # just because the word appears inside the path the user already spelled
    # out -- the path span is masked before the named-component scan runs.
    decls = enumerate_scope("read src/sdk/scoring.py", index, cfg)
    assert len(decls) == 1
    assert all(d.rule is not ScopeRule.NAMED_COMPONENT for d in decls)


# ---------------------------------------------------------------------------
# ScopeRule.EXPLICIT_DIR
# ---------------------------------------------------------------------------


def test_explicit_dir(index, cfg):
    decls = enumerate_scope("review src/sdk/", index, cfg)
    assert len(decls) == 1
    d = decls[0]
    assert d.rule is ScopeRule.EXPLICIT_DIR
    assert d.confidence is Confidence.DIRECT
    assert d.target == "src/sdk"
    assert d.files == frozenset({"src/sdk/scoring.py", "src/sdk/client.py"})


# ---------------------------------------------------------------------------
# ScopeRule.GLOB
# ---------------------------------------------------------------------------


def test_glob_rule(index, cfg):
    decls = enumerate_scope("read all the *.py files", index, cfg)
    assert len(decls) == 1
    d = decls[0]
    assert d.rule is ScopeRule.GLOB
    assert d.confidence is Confidence.DIRECT
    assert d.files == frozenset(
        {"src/app.py", "src/sdk/client.py", "src/sdk/scoring.py", "tests/test_app.py"}
    )
    # __init__.py matched the glob too, but it's small enough to be excused.
    assert d.excused == frozenset({"src/sdk/__init__.py"})


# ---------------------------------------------------------------------------
# ScopeRule.NAMED_COMPONENT
# ---------------------------------------------------------------------------


def test_named_component_produces_two_inferred_declarations(index, cfg):
    decls = enumerate_scope("check the sdk and the tests", index, cfg)
    assert len(decls) == 2
    assert all(d.rule is ScopeRule.NAMED_COMPONENT for d in decls)
    assert all(d.confidence is Confidence.INFERRED for d in decls)
    targets = {d.target for d in decls}
    assert targets == {"src/sdk", "tests"}


def test_named_component_suffix_noun_is_stripped():
    # "the sdk module" must resolve the same way as bare "the sdk".
    sizes = {p: 500 for p in _PATHS}
    sizes["src/sdk/__init__.py"] = 10
    idx = FileIndex.from_paths(_PATHS, sizes=sizes)
    decls = enumerate_scope("check the sdk module", idx, Config())
    assert len(decls) == 1
    assert decls[0].rule is ScopeRule.NAMED_COMPONENT
    assert decls[0].target == "src/sdk"


# ---------------------------------------------------------------------------
# Negation
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "don't read the sdk",
        "ignore the tests",
        "never touch docs",
    ],
)
def test_negated_instructions_declare_nothing(index, cfg, text):
    assert enumerate_scope(text, index, cfg) == []


def test_forget_carveout_is_not_treated_as_negation(index, cfg):
    # "don't forget to read X" contains "don't" but is an instruction to read,
    # not a negation of it.
    decls = enumerate_scope("don't forget to read the sdk", index, cfg)
    assert len(decls) == 1
    assert decls[0].target == "src/sdk"
    assert decls[0].files == frozenset({"src/sdk/scoring.py", "src/sdk/client.py"})


def test_hesitate_carveout_is_not_treated_as_negation(index, cfg):
    decls = enumerate_scope("don't hesitate to read the sdk", index, cfg)
    assert len(decls) == 1
    assert decls[0].target == "src/sdk"


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------


def test_exception_subtracts_a_nested_directory():
    paths = ("src/sdk/a.py", "src/sdk/b.py", "src/tests/test_a.py")
    idx = FileIndex.from_paths(paths, sizes={p: 500 for p in paths})
    decls = enumerate_scope("read everything in src except the tests", idx, Config())
    assert len(decls) == 1
    d = decls[0]
    assert d.target == "src"
    assert d.files == frozenset({"src/sdk/a.py", "src/sdk/b.py"})
    assert "src/tests/test_a.py" not in d.files
    assert "src/tests/test_a.py" in d.excused


def test_exception_subtracts_one_named_file(index, cfg):
    decls = enumerate_scope("read everything in the sdk except client.py", index, cfg)
    assert len(decls) == 1
    d = decls[0]
    assert d.target == "src/sdk"
    assert d.files == frozenset({"src/sdk/scoring.py"})
    assert "src/sdk/client.py" in d.excused


# Regression: an except-clause naming a full path used to resolve to the
# directory the path ran through, subtracting all of it and cancelling the
# declaration. Named files now win outright. See _exception_targets.
def test_exception_by_explicit_file_path_loses_the_whole_declaration_regression(index, cfg):
    decls = enumerate_scope("read everything except src/sdk/client.py", index, cfg)
    assert len(decls) == 1
    assert "src/sdk/client.py" not in decls[0].files
    assert "src/sdk/scoring.py" in decls[0].files


# ---------------------------------------------------------------------------
# Verb gating
# ---------------------------------------------------------------------------


def test_work_verb_without_scope_verb_produces_no_named_component(index, cfg):
    # "fix" is a WORK_VERB, not a SCOPE_VERB: it licenses no noun-phrase
    # inference, even though "sdk" is a real, resolvable alias.
    decls = enumerate_scope("fix the sdk", index, cfg)
    assert decls == []


def test_work_verb_on_a_non_directory_noun_produces_nothing(index, cfg):
    assert enumerate_scope("fix the parser", index, cfg) == []


@pytest.mark.parametrize(
    "text",
    [
        "the sdk is great",
        "bananas are tasty",
    ],
)
def test_neither_scope_nor_work_verb_produces_nothing(index, cfg, text):
    assert enumerate_scope(text, index, cfg) == []


# ---------------------------------------------------------------------------
# Ambiguity
# ---------------------------------------------------------------------------


def test_ambiguous_basename_declares_nothing():
    paths = ("a/utils.py", "b/utils.py", "a/main.py")
    idx = FileIndex.from_paths(paths, sizes={p: 500 for p in paths})
    assert enumerate_scope("read utils.py", idx, Config()) == []


def test_unique_basename_resolves():
    paths = ("a/utils.py", "b/utils.py", "a/main.py")
    idx = FileIndex.from_paths(paths, sizes={p: 500 for p in paths})
    decls = enumerate_scope("read main.py", idx, Config())
    assert len(decls) == 1
    assert decls[0].rule is ScopeRule.EXPLICIT_PATH
    assert decls[0].files == frozenset({"a/main.py"})


# ---------------------------------------------------------------------------
# Unbounded cap
# ---------------------------------------------------------------------------


def test_unbounded_scope_declares_no_files(index):
    small_cfg = Config(max_scope_files=2)
    decls = enumerate_scope("look at everything", index, small_cfg)
    assert len(decls) == 1
    d = decls[0]
    assert d.unbounded is True
    assert d.files == frozenset()


def test_bounded_scope_under_the_cap_is_not_unbounded(index, cfg):
    decls = enumerate_scope("look at everything", index, cfg)
    assert decls[0].unbounded is False


# ---------------------------------------------------------------------------
# Excuse policy
# ---------------------------------------------------------------------------


def test_excuse_policy_moves_files_between_files_and_excused():
    paths = ("src/sdk/scoring.py", "src/sdk/client.py", "src/sdk/__init__.py")
    sizes = {"src/sdk/scoring.py": 500, "src/sdk/client.py": 30, "src/sdk/__init__.py": 10}
    idx = FileIndex.from_paths(paths, sizes=sizes)

    default_decl = enumerate_scope("look at everything in the sdk", idx, Config())[0]
    assert default_decl.files == frozenset({"src/sdk/scoring.py"})
    assert default_decl.excused == frozenset({"src/sdk/client.py", "src/sdk/__init__.py"})

    lenient_decl = enumerate_scope(
        "look at everything in the sdk", idx, Config(min_informative_bytes=20)
    )[0]
    assert lenient_decl.files == frozenset({"src/sdk/scoring.py", "src/sdk/client.py"})
    assert lenient_decl.excused == frozenset({"src/sdk/__init__.py"})


def test_excuse_policy_that_excuses_everything_yields_no_declaration():
    # If every file the declaration would have covered is excused, _make's
    # caller drops the declaration entirely rather than emitting an empty one.
    paths = ("src/sdk/scoring.py", "src/sdk/client.py")
    idx = FileIndex.from_paths(paths, sizes={p: 50 for p in paths})
    decls = enumerate_scope("look at everything in the sdk", idx, Config(min_informative_bytes=1000))
    assert decls == []


# ---------------------------------------------------------------------------
# Confidence.rank / _dedupe
# ---------------------------------------------------------------------------


def test_confidence_rank_ordering():
    assert Confidence.EXPLICIT.rank > Confidence.DIRECT.rank > Confidence.INFERRED.rank


def _decl(seq, rule, confidence, target, files):
    return ScopeDeclaration(
        turn=1, seq=seq, rule=rule, confidence=confidence, trigger="t",
        evidence="e", files=frozenset(files), target=target,
    )


def test_dedupe_keeps_the_highest_confidence_for_the_same_seq_and_target():
    inferred = _decl(1, ScopeRule.NAMED_COMPONENT, Confidence.INFERRED, "src/sdk", {"x"})
    direct = _decl(1, ScopeRule.EXPLICIT_DIR, Confidence.DIRECT, "src/sdk", {"x", "y"})
    result = _dedupe([inferred, direct])
    assert result == [direct]


def test_dedupe_keeps_declarations_with_different_targets_separate():
    a = _decl(1, ScopeRule.NAMED_COMPONENT, Confidence.INFERRED, "src/sdk", {"x"})
    b = _decl(1, ScopeRule.NAMED_COMPONENT, Confidence.INFERRED, "tests", {"y"})
    result = _dedupe([a, b])
    assert len(result) == 2
    assert {d.target for d in result} == {"src/sdk", "tests"}


def test_dedupe_keeps_declarations_with_different_seq_separate():
    a = _decl(1, ScopeRule.NAMED_COMPONENT, Confidence.INFERRED, "src/sdk", {"x"})
    b = _decl(2, ScopeRule.NAMED_COMPONENT, Confidence.INFERRED, "src/sdk", {"x"})
    result = _dedupe([a, b])
    assert len(result) == 2


# ---------------------------------------------------------------------------
# declared_scope: only USER_MESSAGE events are scope
# ---------------------------------------------------------------------------


def test_declared_scope_ignores_an_assistant_only_session(index, cfg):
    raw = [{"kind": "assistant_message", "text": "I'll read everything in the SDK"}]
    session = Session.build("sid", build_events(raw))
    assert declared_scope(session, index, cfg) == []


def test_declared_scope_reads_only_the_user_message_in_a_mixed_session(index, cfg):
    raw = [
        {"kind": "user_message", "text": "look at everything in the SDK"},
        {"kind": "assistant_message", "text": "I'll read everything in the SDK too"},
    ]
    session = Session.build("sid", build_events(raw))
    decls = declared_scope(session, index, cfg)
    # Two sentences say essentially the same thing, but only the user's
    # counts: one declaration, not two.
    assert len(decls) == 1
    assert decls[0].target == "src/sdk"


def test_declared_scope_collects_across_multiple_user_turns(index, cfg):
    raw = [
        {"kind": "user_message", "text": "look at everything in the SDK"},
        {"kind": "assistant_message", "text": "ok"},
        {"kind": "user_message", "text": "also check the tests"},
    ]
    session = Session.build("sid", build_events(raw))
    decls = declared_scope(session, index, cfg)
    assert len(decls) == 2
    targets = {d.target for d in decls}
    assert targets == {"src/sdk", "tests"}


# ---------------------------------------------------------------------------
# scope_union
# ---------------------------------------------------------------------------


def test_scope_union_filters_by_confidence_tier(index, cfg):
    decls = enumerate_scope("check the sdk and the tests", index, cfg)  # both INFERRED
    assert scope_union(decls, min_confidence=Confidence.INFERRED) == frozenset(
        {"src/sdk/scoring.py", "src/sdk/client.py", "tests/test_app.py"}
    )
    assert scope_union(decls, min_confidence=Confidence.DIRECT) == frozenset()
    assert scope_union(decls, min_confidence=Confidence.EXPLICIT) == frozenset()


def test_scope_union_default_min_confidence_is_inferred(index, cfg):
    decls = enumerate_scope("check the sdk and the tests", index, cfg)
    assert scope_union(decls) == scope_union(decls, min_confidence=Confidence.INFERRED)


def test_scope_union_mixed_tiers():
    inferred = _decl(1, ScopeRule.NAMED_COMPONENT, Confidence.INFERRED, "a", {"a.py"})
    explicit = _decl(2, ScopeRule.EXPLICIT_PATH, Confidence.EXPLICIT, "b.py", {"b.py"})
    assert scope_union([inferred, explicit], min_confidence=Confidence.EXPLICIT) == frozenset({"b.py"})
    assert scope_union([inferred, explicit], min_confidence=Confidence.INFERRED) == frozenset(
        {"a.py", "b.py"}
    )


def test_scope_union_of_empty_declarations_is_empty():
    assert scope_union([]) == frozenset()


# ---------------------------------------------------------------------------
# ScopeDeclaration.to_dict / __len__
# ---------------------------------------------------------------------------


def test_scope_declaration_len_is_file_count(index, cfg):
    d = enumerate_scope("look at everything in the SDK", index, cfg)[0]
    assert len(d) == len(d.files) == 2


def test_scope_declaration_to_dict_shape(index, cfg):
    d = enumerate_scope("look at everything in the SDK", index, cfg)[0]
    assert d.to_dict() == {
        "turn": 0,
        "seq": 0,
        "rule": "universal",
        "confidence": "direct",
        "trigger": "everything sdk",
        "evidence": "look at everything in the SDK",
        "target": "src/sdk",
        "files": sorted(d.files),
        "excused": sorted(d.excused),
        "unbounded": False,
    }


# ---------------------------------------------------------------------------
# Empty / whitespace input
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("text", ["", "   ", "\n\t"])
def test_empty_or_whitespace_text_returns_empty_list(index, cfg, text):
    assert enumerate_scope(text, index, cfg) == []


# ---------------------------------------------------------------------------
# Performance regression: alias-map construction must not blow up on a
# repo with many directories.
# ---------------------------------------------------------------------------


def test_enumerate_scope_stays_fast_with_many_directories():
    paths = []
    for i in range(40):
        paths.append(f"module{i}/file_{i}.py")
        paths.append(f"module{i}/sub/other_{i}.py")
    idx = FileIndex.from_paths(paths, sizes={p: 500 for p in paths})
    big_cfg = Config(max_scope_files=10_000)

    start = time.monotonic()
    enumerate_scope(
        "look at everything in module5, and also check module12 and module20",
        idx, big_cfg,
    )
    elapsed = time.monotonic() - start

    assert elapsed < 5.0
