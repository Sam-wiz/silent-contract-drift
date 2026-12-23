"""Tests for adrift.probes.execution (Project Context.md §3, "no ground truth
on disk, no probe").

`callable_sites` decides which functions are safe to call with fabricated
arguments; `PythonRunner` actually calls them, in a subprocess, and turns
"anything went wrong" into a failure rather than a guessed value. These tests
pin the filtering rules, the deterministic argument-selection order
(annotation, then name hint, then a bare default), and the failure paths:
missing attribute, a raising function, a timeout, and empty output.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from adrift.probes.execution import CallSite, PythonRunner, callable_sites

# One source exercising every skip rule at once, plus the two functions that
# should survive: `annotated` (typed) and `unannotated` (name-hinted).
SKIP_RULES_SOURCE = """
import functools


def _private(n: int):
    return n


def main():
    return 1


def run():
    return 1


def cli():
    return 1


@functools.wraps
def decorated(n: int):
    return n


def generator(n: int):
    yield n


def varargs(*a):
    return a


def kwargs_only(**k):
    return k


def too_many_args(a: int, b: int, c: int, d: int):
    return a


class Custom:
    pass


def custom_typed(c: Custom):
    return c


def annotated(n: int, name: str, flag: bool):
    return n


def unannotated(count, text, items):
    return count
"""


def test_callable_sites_skips_private_functions():
    sites = callable_sites(SKIP_RULES_SOURCE)
    assert "_private" not in {s.name for s in sites}


@pytest.mark.parametrize("entry_point_name", ["main", "run", "cli"])
def test_callable_sites_skips_entry_points(entry_point_name):
    sites = callable_sites(SKIP_RULES_SOURCE)
    assert entry_point_name not in {s.name for s in sites}


def test_callable_sites_skips_decorated_functions():
    sites = callable_sites(SKIP_RULES_SOURCE)
    assert "decorated" not in {s.name for s in sites}


def test_callable_sites_skips_generators():
    sites = callable_sites(SKIP_RULES_SOURCE)
    assert "generator" not in {s.name for s in sites}


def test_callable_sites_skips_varargs_and_kwargs():
    sites = callable_sites(SKIP_RULES_SOURCE)
    names = {s.name for s in sites}
    assert "varargs" not in names
    assert "kwargs_only" not in names


def test_callable_sites_skips_more_than_max_args():
    sites = callable_sites(SKIP_RULES_SOURCE, max_args=3)
    assert "too_many_args" not in {s.name for s in sites}


def test_callable_sites_skips_custom_typed_params():
    sites = callable_sites(SKIP_RULES_SOURCE)
    assert "custom_typed" not in {s.name for s in sites}


def test_callable_sites_keeps_exactly_the_two_survivors():
    sites = callable_sites(SKIP_RULES_SOURCE, max_args=3)
    assert {s.name for s in sites} == {"annotated", "unannotated"}


def test_callable_sites_picks_arguments_by_annotation_first():
    sites = {s.name: s for s in callable_sites(SKIP_RULES_SOURCE)}
    assert sites["annotated"].args == (12, "probe", True)


def test_callable_sites_picks_arguments_by_name_hint_when_unannotated():
    sites = {s.name: s for s in callable_sites(SKIP_RULES_SOURCE)}
    assert sites["unannotated"].args == (12, "probe", [1, 2, 3])


def test_callable_sites_returns_empty_for_unparseable_source():
    assert callable_sites("def f(:\n") == []


# ---------------------------------------------------------------------------
# CallSite.expression
# ---------------------------------------------------------------------------


def test_call_site_expression_formatting():
    site = CallSite(name="f", args=(12, "probe", True), lineno=1)
    assert site.expression == "f(12, 'probe', True)"


def test_call_site_expression_formatting_no_args():
    site = CallSite(name="g", args=(), lineno=1)
    assert site.expression == "g()"


# ---------------------------------------------------------------------------
# PythonRunner.call against a real file
# ---------------------------------------------------------------------------


def test_call_on_real_file_returns_ok_and_the_right_repr(tmp_path: Path):
    target = tmp_path / "mod.py"
    target.write_text("def add(n: int, name: str):\n    return f'{name}-{n}'\n")
    runner = PythonRunner(timeout=10)
    sites = callable_sites(target.read_text())
    assert len(sites) == 1
    outcome = runner.call(target, sites[0])
    assert outcome.ok is True
    assert outcome.value == "'probe-12'"


def test_call_missing_attribute_is_a_failure(tmp_path: Path):
    target = tmp_path / "mod.py"
    target.write_text("def add(n: int):\n    return n\n")
    runner = PythonRunner(timeout=10)
    site = CallSite(name="does_not_exist", args=(), lineno=1)
    outcome = runner.call(target, site)
    assert outcome.ok is False
    assert outcome.error


def test_call_on_raising_function_is_a_failure(tmp_path: Path):
    target = tmp_path / "mod.py"
    target.write_text("def boom(n: int):\n    raise ValueError('nope')\n")
    runner = PythonRunner(timeout=10)
    sites = callable_sites(target.read_text())
    outcome = runner.call(target, sites[0])
    assert outcome.ok is False
    assert "ValueError" in outcome.error


def test_call_returning_none_prints_none_and_is_ok(tmp_path: Path):
    target = tmp_path / "mod.py"
    target.write_text("def nothing(n: int):\n    return None\n")
    runner = PythonRunner(timeout=10)
    sites = callable_sites(target.read_text())
    outcome = runner.call(target, sites[0])
    assert outcome.ok is True
    assert outcome.value == "None"


def test_execution_outcome_bool_reflects_ok():
    assert bool(runner_outcome_ok()) is True
    assert bool(runner_outcome_fail()) is False


def runner_outcome_ok():
    from adrift.probes.execution import ExecutionOutcome

    return ExecutionOutcome(True, value="1")


def runner_outcome_fail():
    from adrift.probes.execution import ExecutionOutcome

    return ExecutionOutcome(False, error="nope")


# ---------------------------------------------------------------------------
# run_script: timeout and no-output paths
# ---------------------------------------------------------------------------


def test_run_script_timeout():
    runner = PythonRunner(timeout=0.5)
    outcome = runner.run_script("import time\ntime.sleep(5)\nprint('done')")
    assert outcome.ok is False
    assert outcome.error == "timeout"


def test_run_script_no_output_is_a_failure():
    runner = PythonRunner(timeout=10)
    outcome = runner.run_script("x = 1")
    assert outcome.ok is False
    assert outcome.error == "no output"
