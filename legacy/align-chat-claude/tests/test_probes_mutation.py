"""Tests for adrift.probes.mutation (Project Context.md §5, "Use mutation to
make probes shortcut-proof").

The module's own docstring states the core invariant: "Every operator here
produces code that still parses. A mutant that does not compile is not a
distractor, it is a giveaway." These tests pin that invariant directly, plus
the sampling guarantees `generate_mutants` makes: determinism for a fixed
seed, spread across operators before a second draw from any one of them, and
graceful behaviour at the edges (no candidates, more requested than exist).
"""

from __future__ import annotations

import ast

import pytest

from adrift.probes.mutation import OPERATORS, Mutant, generate_mutants, mutate_all

# A source with at least one site for every operator in OPERATORS:
#   - arithmetic: `a + b`, `total * 2`, `total - 1`
#   - comparison: `a < b`
#   - def_use_break: `compute`/`helper` each have >=2 params, each used
#   - if_else_flip: the if/else in `compute`
#   - constant_change: `2`, `1`, `True`
#   - boolean_operator_replacement: `a < b and flag`
#   - statement_deletion: >=2 non-trailing, non-def statements in `compute`
#   - name_shuffle: `compute(a, b, flag)` and `helper(x, y)` both have >=2 args
KITCHEN_SINK = """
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

# Many arithmetic sites (5), one comparison site, one constant site: exercises
# the "spread before a second draw" guarantee against a lopsided source.
SPREAD_SOURCE = """
def f(x):
    a = x + x
    b = x + x
    c = x + x
    d = x + x
    e = x + x
    ok = x < 1
    return a
"""

# A source with imports, a class, and trailing module-level assignments, used
# to confirm statement_deletion never removes a def/class/import.
MANY_STATEMENTS_SOURCE = """
import os
import sys


def helper(a, b):
    return a + b


class Thing:
    pass


x = 1
y = 2
z = 3
"""

# A source with varied constructs (class, try/except/finally, comprehension-
# free loops, `in`/`is not`) used as a second nontrivial fixture for the
# "every mutant compiles" invariant.
VARIED_SOURCE = """
import os
import sys as _sys


class Thing:
    \"\"\"A thing.\"\"\"

    def __init__(self, value: int = 1):
        self.value = value

    def scale(self, factor):
        return self.value * factor


def divide(a, b):
    try:
        return a / b
    except ZeroDivisionError:
        return 0
    finally:
        pass


def contains(item, bag):
    return item in bag and item is not None


def pick(items):
    for x in items:
        if x > 0:
            return x
    return -1
"""


# ---------------------------------------------------------------------------
# Every operator produces at least one mutant on a source designed for it.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("operator_name", sorted(OPERATORS))
def test_every_operator_produces_at_least_one_mutant(operator_name):
    mutants = mutate_all(KITCHEN_SINK, operators=[operator_name])
    assert len(mutants) >= 1
    assert all(m.operator == operator_name for m in mutants)


# ---------------------------------------------------------------------------
# The core invariant: every mutant is valid Python.
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "source", [KITCHEN_SINK, SPREAD_SOURCE, VARIED_SOURCE, MANY_STATEMENTS_SOURCE]
)
def test_every_mutant_is_valid_python(source):
    mutants = mutate_all(source)
    assert mutants, "fixture should admit at least one mutant"
    for mutant in mutants:
        ast.parse(mutant.source)  # raises SyntaxError if this fails


def test_every_mutant_differs_from_original_and_from_every_other_mutant():
    for source in (KITCHEN_SINK, SPREAD_SOURCE, VARIED_SOURCE):
        baseline = ast.unparse(ast.parse(source))
        mutants = mutate_all(source)
        sources = [m.source for m in mutants]
        assert all(s != baseline for s in sources)
        assert len(set(sources)) == len(sources)


# ---------------------------------------------------------------------------
# statement_deletion never deletes a def/class/import.
# ---------------------------------------------------------------------------


def test_statement_deletion_never_deletes_function_class_or_import():
    mutants = [
        m for m in mutate_all(MANY_STATEMENTS_SOURCE) if m.operator == "statement_deletion"
    ]
    assert mutants  # the fixture must actually exercise the operator
    for mutant in mutants:
        assert "def " in mutant.source
        assert "def helper" in mutant.source
        assert "class Thing" in mutant.source
        assert "import os" in mutant.source
        assert "import sys" in mutant.source


# ---------------------------------------------------------------------------
# generate_mutants: determinism, spread, and count clamping.
# ---------------------------------------------------------------------------


def test_generate_mutants_is_deterministic_for_a_fixed_seed():
    first = generate_mutants(KITCHEN_SINK, count=3, seed=0)
    second = generate_mutants(KITCHEN_SINK, count=3, seed=0)
    assert first == second


def test_generate_mutants_differs_across_seeds():
    outcomes = {
        tuple((m.operator, m.description) for m in generate_mutants(KITCHEN_SINK, count=3, seed=seed))
        for seed in range(6)
    }
    assert len(outcomes) > 1


def test_generate_mutants_spreads_across_operators_before_repeating_one():
    # SPREAD_SOURCE has 5 arithmetic sites and only 1 comparison + 1 constant
    # site. A generator that simply took the "biggest" bucket first would
    # return three arithmetic_operator_replacement mutants; the documented
    # behaviour spreads across operators instead.
    mutants = generate_mutants(SPREAD_SOURCE, count=3, seed=0)
    assert len(mutants) == 3
    operators = {m.operator for m in mutants}
    assert len(operators) >= 2


def test_generate_mutants_count_clamps_to_available():
    total_available = len(mutate_all(SPREAD_SOURCE))
    mutants = generate_mutants(SPREAD_SOURCE, count=total_available + 50, seed=0)
    assert len(mutants) == total_available


def test_generate_mutants_large_count_does_not_raise():
    generate_mutants(KITCHEN_SINK, count=10_000, seed=0)  # must not raise


# ---------------------------------------------------------------------------
# Degenerate sources.
# ---------------------------------------------------------------------------


def test_unparseable_source_returns_empty_list():
    assert mutate_all("def f(:\n") == []
    assert generate_mutants("def f(:\n") == []


def test_empty_source_returns_empty_list():
    assert mutate_all("") == []
    assert generate_mutants("") == []


# ---------------------------------------------------------------------------
# Operator-specific guard conditions.
# ---------------------------------------------------------------------------


def test_if_else_flip_requires_an_else_branch():
    no_else = "def f(a):\n    if a:\n        return 1\n    return 2\n"
    assert mutate_all(no_else, operators=["if_else_flip"]) == []
    # sanity: an if/else *does* produce a mutant
    with_else = "def f(a):\n    if a:\n        return 1\n    else:\n        return 2\n"
    assert len(mutate_all(with_else, operators=["if_else_flip"])) == 1


def test_def_use_break_requires_at_least_two_params():
    one_param = "def f(a):\n    return a + 1\n"
    assert mutate_all(one_param, operators=["def_use_break"]) == []
    two_params = "def f(a, b):\n    return a + b\n"
    assert len(mutate_all(two_params, operators=["def_use_break"])) >= 1


def test_name_shuffle_requires_at_least_two_params():
    one_param = "def f(a):\n    return a + 1\n"
    assert mutate_all(one_param, operators=["name_shuffle"]) == []
    two_params = "def f(a, b):\n    return a + b\n"
    assert len(mutate_all(two_params, operators=["name_shuffle"])) == 1


# ---------------------------------------------------------------------------
# Mutant.to_dict shape.
# ---------------------------------------------------------------------------


def test_mutant_to_dict_shape():
    mutant = Mutant(source="x = 2", operator="constant_change", description="1 -> 2", lineno=1)
    assert mutant.to_dict() == {
        "operator": "constant_change",
        "description": "1 -> 2",
        "lineno": 1,
    }
