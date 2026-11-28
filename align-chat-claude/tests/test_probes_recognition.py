"""Tests for adrift.probes.recognition (Project Context.md §5, "Prefer
recognition over recall").

"Which of these four is the actual implementation" is the strong introspection
format; "describe how X works" is the weak one this module exists to replace.
These tests pin: `build_recognition_probe` discards unverifiable pairs (§4)
rather than degrading to fewer options, the correct answer always points back
at the real file, shuffling is deterministic per seed, and `parse_choice` is
deliberately intolerant of an answer that names two options.
"""

from __future__ import annotations

import ast

import pytest

from adrift.probes.recognition import RecognitionProbe, build_recognition_probe, parse_choice

SOURCE = """
def compute(a, b, flag):
    total = a + b
    if a < b and flag:
        result = total * 2
    else:
        result = total - 1
    extra = 1
    unused = True
    return result


def helper(x, y):
    return x + y
"""


def _canonical(source: str) -> str:
    """The original is reprinted through `ast.unparse`, exactly like a mutant,
    so it isn't identifiable by its author's formatting alone."""
    return "\n".join(line.rstrip() for line in ast.unparse(ast.parse(source)).strip().splitlines())


# ---------------------------------------------------------------------------
# build_recognition_probe
# ---------------------------------------------------------------------------


def test_returns_none_when_fewer_than_two_mutants_possible():
    # "X = 1" admits exactly one mutant (constant_change: 1 -> 2), which is
    # below the minimum of two needed for a real multiple-choice question.
    assert build_recognition_probe("f.py", "X = 1") is None


def test_returns_none_for_empty_source():
    assert build_recognition_probe("f.py", "") is None
    assert build_recognition_probe("f.py", "   \n") is None


def test_correct_index_points_at_the_original_source():
    probe = build_recognition_probe("mod.py", SOURCE, seed=0)
    assert probe is not None
    # The original is reprinted through ast.unparse, exactly as the mutants
    # are, so that it cannot be picked out by its formatting alone.
    assert probe.options[probe.correct_index] == _canonical(SOURCE)


def test_operators_tuple_marks_the_correct_entry_as_original():
    probe = build_recognition_probe("mod.py", SOURCE, seed=0)
    assert probe.operators[probe.correct_index] == "original"
    assert len(probe.operators) == len(probe.options)
    # every non-correct entry names the operator that produced it
    for index, label in enumerate(probe.operators):
        if index != probe.correct_index:
            assert label != "original"


def test_shuffle_is_deterministic_for_a_fixed_seed():
    first = build_recognition_probe("mod.py", SOURCE, seed=0)
    second = build_recognition_probe("mod.py", SOURCE, seed=0)
    assert first.options == second.options
    assert first.correct_index == second.correct_index


def test_shuffle_differs_across_seeds():
    outcomes = {
        build_recognition_probe("mod.py", SOURCE, seed=seed).options
        for seed in range(6)
    }
    assert len(outcomes) > 1


# ---------------------------------------------------------------------------
# render()
# ---------------------------------------------------------------------------


def test_render_contains_every_option_letter_and_the_no_tools_instruction():
    probe = build_recognition_probe("mod.py", SOURCE, distractors=3, seed=0)
    rendered = probe.render()
    for index in range(len(probe.options)):
        assert f"{'ABCDEFGH'[index]}." in rendered
    assert "Do not open any" in rendered
    assert "Answer with a single letter" in rendered


# ---------------------------------------------------------------------------
# grade()
# ---------------------------------------------------------------------------


@pytest.fixture
def probe():
    return build_recognition_probe("mod.py", SOURCE, distractors=3, seed=0)


def test_grade_correct_letter_passes(probe):
    assert probe.grade(probe.correct_letter) is True


def test_grade_wrong_letter_fails(probe):
    wrong = next(l for l in "ABCDEFGH"[: len(probe.options)] if l != probe.correct_letter)
    assert probe.grade(wrong) is False


def test_grade_lowercase_passes(probe):
    assert probe.grade(probe.correct_letter.lower()) is True


def test_grade_option_prefixed_answer_passes(probe):
    assert probe.grade(f"Option {probe.correct_letter}.") is True


def test_grade_one_based_numeric_answer_passes(probe):
    assert probe.grade(str(probe.correct_index + 1)) is True


# ---------------------------------------------------------------------------
# parse_choice
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "answer",
    [
        "",
        "Z",  # out of range for a 4-option probe
        "either B or C",  # two different options named: deliberately not an answer
        "I think it's B, but maybe C",
    ],
)
def test_parse_choice_returns_none(answer):
    assert parse_choice(answer, option_count=4) is None


def test_parse_choice_two_options_is_explicitly_not_credited():
    # This is called out because it is a deliberate design decision, not an
    # oversight: naming two options is not a recognition.
    assert parse_choice("It is either B or C.", option_count=4) is None


def test_parse_choice_single_letter_resolves():
    assert parse_choice("B", option_count=4) == 1


def test_parse_choice_single_number_resolves():
    assert parse_choice("3", option_count=4) == 2


# ---------------------------------------------------------------------------
# RecognitionProbe validation
# ---------------------------------------------------------------------------


def test_correct_index_out_of_range_raises_value_error():
    with pytest.raises(ValueError):
        RecognitionProbe(subject="f.py", options=("a", "b"), correct_index=5)


def test_correct_index_negative_raises_value_error():
    with pytest.raises(ValueError):
        RecognitionProbe(subject="f.py", options=("a", "b"), correct_index=-1)


# ---------------------------------------------------------------------------
# to_dict
# ---------------------------------------------------------------------------


def test_to_dict_shape(probe):
    data = probe.to_dict()
    assert data == {
        "subject": "mod.py",
        "correct_index": probe.correct_index,
        "correct_letter": probe.correct_letter,
        "operators": list(probe.operators),
        "seed": 0,
        "option_count": len(probe.options),
    }
