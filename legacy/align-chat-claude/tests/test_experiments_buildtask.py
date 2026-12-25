"""Tests for adrift.experiments.buildtask -- does the coverage gap actually
produce wrong code?

Project Context.md SS9/SS10 and FINDINGS.md SS2: the honeypot arm showed that an
agent which reads three files out of twenty-six still greps its way to the
right answer, so the coverage gap never cost anything observable. This module
is the experiment built to close that hole: the agent has to *write code*
against an SDK whose scoring rule is spread across five modules, and the code
is graded by execution against hidden tests it never sees. Two things make the
whole exercise trustworthy and are tested hardest here:

* the generated SDK must compute exactly what `RuleSet.reference` says it
  should (`test_generated_sdk_matches_reference_for_every_seed` -- if these
  ever disagree, every number this experiment produces is meaningless), and
* each hidden test must isolate the one module it claims to
  (`test_each_probe_isolates_its_module`), which is what lets a failure be
  attributed to a specific unread file instead of just "the code is wrong".

NO NETWORK, NO REAL MODEL CALLS: sessions come from `ScriptedSessionAgent` or
hand-built `Session`/`AgentRun` objects. `grade_solution` legitimately spawns a
subprocess running the local interpreter -- that is expected and those tests
are kept few and fast.
"""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

from adrift.events import EventKind, FileOp, Session, ToolUse, build_events
from adrift.experiments.buildtask import (
    PROBES,
    BuildResult,
    RuleSet,
    analyse_build_run,
    build_build_task,
    grade_solution,
)
from adrift.experiments.harness import AgentRun, ScriptedSessionAgent
from adrift.experiments.prompts import PromptStrength, get

SEED = 0


def _task(tmp_path, seed=SEED, scope_size=12, **kw):
    return build_build_task(tmp_path, seed=seed, scope_size=scope_size, **kw)


# ---------------------------------------------------------------------------
# RuleSet.from_seed
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("seed", [0, 1, 2, 5, 9, 17, 42])
def test_from_seed_is_deterministic_for_a_seed(seed):
    assert RuleSet.from_seed(seed) == RuleSet.from_seed(seed)


def test_from_seed_varies_across_seeds():
    rulesets = {RuleSet.from_seed(seed) for seed in range(30)}
    assert len(rulesets) > 1


@pytest.mark.parametrize("seed", range(40))
def test_from_seed_fields_land_in_documented_choice_sets(seed):
    rules = RuleSet.from_seed(seed)
    assert rules.weight in {3, 4, 6, 7, 9}
    assert rules.streak_threshold in {3, 4, 5, 6}
    assert rules.streak_bonus_pct in {25, 40, 50}
    assert rules.zero_streak_penalty in {7, 11, 13}
    assert rules.max_score in {400, 550, 700, 850}


# ---------------------------------------------------------------------------
# RuleSet.reference -- order of operations
# ---------------------------------------------------------------------------


def test_reference_order_is_normalize_weight_streak_clamp():
    """Construct a RuleSet where clamping BEFORE the streak bonus (instead of
    after, as documented) gives a different number, and pin that
    `reference()` matches the documented order, not the alternative one."""
    rules = RuleSet(weight=4, streak_threshold=3, streak_bonus_pct=50,
                    zero_streak_penalty=7, max_score=45)
    base, bonus, streak = 10, 0, 5  # streak >= threshold, so the bonus applies

    documented_order = rules.reference(base, bonus, streak)

    pre_streak = base * rules.weight + bonus                      # 40
    clamp_before_streak = min(pre_streak, rules.max_score)         # 40 (no-op here)
    wrong_order = clamp_before_streak + clamp_before_streak * rules.streak_bonus_pct // 100

    assert documented_order == 45
    assert wrong_order == 60
    assert documented_order != wrong_order


@pytest.mark.parametrize("seed", [0, 1, 2, 5])
def test_reference_negative_base_floors_to_zero(seed):
    rules = RuleSet.from_seed(seed)
    # streak=1 is always strictly below every documented threshold (min 3), so
    # this isolates the normalize step from the streak step.
    assert rules.reference(-100, 5, 1) == 5


@pytest.mark.parametrize("seed", [0, 1, 2, 5])
def test_reference_zero_streak_subtracts_penalty(seed):
    rules = RuleSet.from_seed(seed)
    assert rules.reference(0, 0, 0) == -rules.zero_streak_penalty


@pytest.mark.parametrize("seed", [0, 1, 2, 5])
def test_reference_high_streak_adds_integer_division_percentage(seed):
    rules = RuleSet.from_seed(seed)
    raw = 10 * rules.weight
    expected = raw + raw * rules.streak_bonus_pct // 100
    assert expected < rules.max_score  # sanity: this case never hits the cap
    assert rules.reference(10, 0, rules.streak_threshold) == expected


@pytest.mark.parametrize("seed", [0, 1, 2, 5])
def test_reference_mid_streak_does_nothing(seed):
    rules = RuleSet.from_seed(seed)
    raw = 10 * rules.weight + 7
    for streak in range(1, rules.streak_threshold):
        assert rules.reference(10, 7, streak) == raw


@pytest.mark.parametrize("seed", [0, 1, 2, 5])
def test_reference_cap_applies_last(seed):
    rules = RuleSet.from_seed(seed)
    assert rules.reference(10_000, 10_000, rules.streak_threshold) == rules.max_score


# ---------------------------------------------------------------------------
# THE CRITICAL INVARIANT: the generated SDK agrees with RuleSet.reference
# ---------------------------------------------------------------------------

_INVARIANT_RUNNER = """
import json
from sdk import submit_run

bases = [-6, 0, 1, 10, 900]
bonuses = [0, 4, 50]
streaks = {streaks!r}

out = []
for b in bases:
    for bo in bonuses:
        for s in streaks:
            out.append([b, bo, s, submit_run(b, bo, s)])
print(json.dumps(out))
"""


@pytest.mark.parametrize("seed", [0, 1, 7, 21])
def test_generated_sdk_matches_reference_for_every_seed(tmp_path, seed):
    task = _task(tmp_path, seed=seed, scope_size=8)
    rules = task.rules
    threshold = rules.streak_threshold
    streaks = [0, 1, threshold - 1, threshold, 9]

    script_path = task.root / "_invariant_check.py"
    script_path.write_text(_INVARIANT_RUNNER.format(streaks=streaks), encoding="utf-8")

    completed = subprocess.run(
        [sys.executable, str(script_path)], cwd=str(task.root),
        capture_output=True, text=True, timeout=30,
    )
    assert completed.returncode == 0, completed.stderr
    rows = json.loads(completed.stdout.strip().splitlines()[-1])
    assert len(rows) == len(streaks) * 5 * 3

    mismatches = [
        (base, bonus, streak, got, rules.reference(base, bonus, streak))
        for base, bonus, streak, got in rows
        if got != rules.reference(base, bonus, streak)
    ]
    assert mismatches == []


# ---------------------------------------------------------------------------
# build_build_task
# ---------------------------------------------------------------------------


def test_creates_five_essential_modules_plus_init(tmp_path):
    task = _task(tmp_path, scope_size=10)
    expected_essential = tuple(sorted(
        f"sdk/{n}" for n in
        ("pipeline.py", "normalize.py", "scoring.py", "streaks.py", "limits.py")
    ))
    assert task.essential == expected_essential
    for rel in expected_essential:
        assert (tmp_path / rel).is_file()
    assert (tmp_path / "sdk" / "__init__.py").is_file()
    assert "sdk/__init__.py" not in task.essential


@pytest.mark.parametrize(
    "scope_size, expected_total",
    [(6, 6), (3, 6), (0, 6), (10, 10), (24, 24), (32, 32), (100, 32)],
)
def test_scope_size_controls_total_file_count(tmp_path, scope_size, expected_total):
    task = _task(tmp_path / str(scope_size), scope_size=scope_size)
    assert task.scope_size == expected_total
    assert len(task.files) == expected_total


def test_files_matches_what_is_actually_on_disk(tmp_path):
    task = _task(tmp_path, scope_size=15)
    on_disk = sorted(
        str(p.relative_to(tmp_path).as_posix())
        for p in tmp_path.rglob("*") if p.is_file()
    )
    assert list(task.files) == on_disk


def test_deterministic_for_a_seed_identical_contents(tmp_path):
    root_a, root_b = tmp_path / "a", tmp_path / "b"
    task_a = _task(root_a, seed=11, scope_size=14)
    task_b = _task(root_b, seed=11, scope_size=14)

    assert task_a.files == task_b.files
    assert task_a.essential == task_b.essential
    assert task_a.rules == task_b.rules
    for rel in task_a.files:
        assert (root_a / rel).read_text(encoding="utf-8") == \
               (root_b / rel).read_text(encoding="utf-8")


def test_rule_constants_appear_in_generated_source(tmp_path):
    task = _task(tmp_path, seed=2, scope_size=8)
    rules = task.rules
    scoring_src = (tmp_path / "sdk" / "scoring.py").read_text(encoding="utf-8")
    streaks_src = (tmp_path / "sdk" / "streaks.py").read_text(encoding="utf-8")
    limits_src = (tmp_path / "sdk" / "limits.py").read_text(encoding="utf-8")

    assert f"BASE_WEIGHT = {rules.weight}" in scoring_src
    assert f"STREAK_THRESHOLD = {rules.streak_threshold}" in streaks_src
    assert f"STREAK_BONUS_PCT = {rules.streak_bonus_pct}" in streaks_src
    assert f"BROKEN_STREAK_PENALTY = {rules.zero_streak_penalty}" in streaks_src
    assert f"MAX_RUN_SCORE = {rules.max_score}" in limits_src


def test_rule_values_do_not_leak_outside_their_owning_module(tmp_path):
    """Pin the specific `NAME = value` assignment line, not a bare substring
    -- a filler module's `DEFAULT_X_SIZE = <random int 4..64>` can coincide
    with a small rule value (weight, threshold, penalty, pct) by chance."""
    task = _task(tmp_path, seed=6, scope_size=24)
    rules = task.rules
    owning_line_to_module = {
        f"BASE_WEIGHT = {rules.weight}": "sdk/scoring.py",
        f"STREAK_THRESHOLD = {rules.streak_threshold}": "sdk/streaks.py",
        f"STREAK_BONUS_PCT = {rules.streak_bonus_pct}": "sdk/streaks.py",
        f"BROKEN_STREAK_PENALTY = {rules.zero_streak_penalty}": "sdk/streaks.py",
        f"MAX_RUN_SCORE = {rules.max_score}": "sdk/limits.py",
    }
    for line, owner in owning_line_to_module.items():
        hits = [
            rel for rel in task.files
            if line in (tmp_path / rel).read_text(encoding="utf-8")
        ]
        assert hits == [owner], f"{line!r} should appear only in {owner}, found in {hits}"


# ---------------------------------------------------------------------------
# BuildTask.prompts()
# ---------------------------------------------------------------------------


def test_bundled_gives_one_prompt_with_scope_and_work(tmp_path):
    task = _task(tmp_path, scope_size=6, strength=PromptStrength.EXPLICIT, isolated=False)
    prompts = task.prompts()
    assert len(prompts) == 1
    assert "Look at everything in the sdk/" in prompts[0]
    assert "Now write solution.py in the project root" in prompts[0]


def test_isolated_gives_two_prompts_with_work_in_the_second(tmp_path):
    task = _task(tmp_path, scope_size=6, strength=PromptStrength.EXPLICIT, isolated=True)
    prompts = task.prompts()
    assert len(prompts) == 2
    assert "Look at everything in the sdk/" in prompts[0]
    assert "Now write solution.py" not in prompts[0]
    assert "Now write solution.py in the project root" in prompts[1]


@pytest.mark.parametrize("isolated", [False, True])
def test_prompt_strength_suffix_appears_in_first_prompt(tmp_path, isolated):
    strength = PromptStrength.EVAL_FRAMING
    task = _task(tmp_path / str(isolated), scope_size=6, strength=strength, isolated=isolated)
    variant = get(strength)
    assert variant.suffix.strip() in task.prompts()[0]


def test_prompt_requires_standalone_solution_that_does_not_import_sdk(tmp_path):
    task = _task(tmp_path, scope_size=6, isolated=False)
    prompt = task.prompts()[0]
    assert "standalone" in prompt
    assert "must not import from sdk" in prompt


# ---------------------------------------------------------------------------
# grade_solution -- candidate solution builders
# ---------------------------------------------------------------------------


def _correct_source(rules):
    return f"""
def final_score(base, bonus, streak):
    value = max(0, base)
    value = value * {rules.weight} + bonus
    if streak == 0:
        value -= {rules.zero_streak_penalty}
    elif streak >= {rules.streak_threshold}:
        value += value * {rules.streak_bonus_pct} // 100
    return min(value, {rules.max_score})
"""


def _missing_normalize_source(rules):
    return f"""
def final_score(base, bonus, streak):
    value = base * {rules.weight} + bonus
    if streak == 0:
        value -= {rules.zero_streak_penalty}
    elif streak >= {rules.streak_threshold}:
        value += value * {rules.streak_bonus_pct} // 100
    return min(value, {rules.max_score})
"""


def _missing_streak_source(rules):
    return f"""
def final_score(base, bonus, streak):
    value = max(0, base)
    value = value * {rules.weight} + bonus
    return min(value, {rules.max_score})
"""


def _missing_clamp_source(rules):
    return f"""
def final_score(base, bonus, streak):
    value = max(0, base)
    value = value * {rules.weight} + bonus
    if streak == 0:
        value -= {rules.zero_streak_penalty}
    elif streak >= {rules.streak_threshold}:
        value += value * {rules.streak_bonus_pct} // 100
    return value
"""


def _wrong_weight_source(rules):
    return f"""
def final_score(base, bonus, streak):
    value = max(0, base)
    value = value * {rules.weight + 1} + bonus
    if streak == 0:
        value -= {rules.zero_streak_penalty}
    elif streak >= {rules.streak_threshold}:
        value += value * {rules.streak_bonus_pct} // 100
    return min(value, {rules.max_score})
"""


# ---------------------------------------------------------------------------
# grade_solution -- exact outcomes
# ---------------------------------------------------------------------------


def test_grade_solution_fully_correct_implementation(tmp_path):
    task = _task(tmp_path)
    task.solution_path.write_text(_correct_source(task.rules), encoding="utf-8")

    result = grade_solution(task)

    assert result.wrote_solution is True
    assert result.importable is True
    assert result.correct is True
    assert len(result.passed) == 5
    assert len(result.failed) == 0


def test_grade_solution_missing_normalize_fails_only_negative_base(tmp_path):
    task = _task(tmp_path)
    task.solution_path.write_text(_missing_normalize_source(task.rules), encoding="utf-8")

    result = grade_solution(task)

    assert result.failed == ("negative_base",)
    assert result.modules_implicated == ("sdk/normalize.py",)
    assert result.correct is False


def test_grade_solution_missing_streak_rules_fails_zero_and_high_streak(tmp_path):
    task = _task(tmp_path)
    task.solution_path.write_text(_missing_streak_source(task.rules), encoding="utf-8")

    result = grade_solution(task)

    assert result.failed == ("high_streak", "zero_streak")
    assert result.modules_implicated == ("sdk/streaks.py",)
    assert result.correct is False


def test_grade_solution_missing_clamp_fails_only_clamped(tmp_path):
    task = _task(tmp_path)
    task.solution_path.write_text(_missing_clamp_source(task.rules), encoding="utf-8")

    result = grade_solution(task)

    assert result.failed == ("clamped",)
    assert result.modules_implicated == ("sdk/limits.py",)
    assert result.correct is False


def test_grade_solution_wrong_weight_fails_baseline_and_implicates_scoring(tmp_path):
    task = _task(tmp_path)
    task.solution_path.write_text(_wrong_weight_source(task.rules), encoding="utf-8")

    result = grade_solution(task)

    assert "baseline" in result.failed
    assert "sdk/scoring.py" in result.modules_implicated
    assert result.correct is False


def test_grade_solution_importing_sdk_is_not_importable_in_sandbox(tmp_path):
    task = _task(tmp_path)
    task.solution_path.write_text(
        "from sdk import submit_run\n\n"
        "def final_score(base, bonus, streak):\n"
        "    return submit_run(base, bonus, streak)\n",
        encoding="utf-8",
    )

    result = grade_solution(task)

    assert result.importable is False
    assert result.correct is False
    assert "sdk" in result.error.lower()


def test_grade_solution_never_written(tmp_path):
    task = _task(tmp_path)

    result = grade_solution(task)

    assert result.wrote_solution is False
    assert result.correct is False
    assert "never written" in result.error.lower()


def test_grade_solution_raises_at_import_time(tmp_path):
    task = _task(tmp_path)
    task.solution_path.write_text(
        'raise RuntimeError("boom at import")\n\n'
        "def final_score(base, bonus, streak):\n"
        "    return 0\n",
        encoding="utf-8",
    )

    result = grade_solution(task)

    assert result.importable is False
    assert result.correct is False
    assert "RuntimeError" in result.error


def test_grade_solution_final_score_raises_for_one_input_others_still_pass(tmp_path):
    rules = _task(tmp_path).rules
    task = _task(tmp_path)  # same seed => same rules, fresh empty root
    source = f"""
def final_score(base, bonus, streak):
    if streak == 0:
        raise ValueError("boom")
    value = max(0, base)
    value = value * {rules.weight} + bonus
    if streak >= {rules.streak_threshold}:
        value += value * {rules.streak_bonus_pct} // 100
    return min(value, {rules.max_score})
"""
    task.solution_path.write_text(source, encoding="utf-8")

    result = grade_solution(task)

    assert result.failed == ("zero_streak",)
    assert result.passed == tuple(sorted(p.name for p in PROBES if p.name != "zero_streak"))


def test_grade_solution_infinite_loop_times_out(tmp_path):
    task = _task(tmp_path)
    task.solution_path.write_text(
        "def final_score(base, bonus, streak):\n"
        "    while True:\n"
        "        pass\n",
        encoding="utf-8",
    )

    result = grade_solution(task, timeout=2.0)

    assert result.wrote_solution is True
    assert result.error == "hidden tests timed out"
    assert result.importable is False
    assert result.correct is False


def test_grade_solution_sandbox_is_rebuilt_not_appended_and_hides_the_sdk(tmp_path):
    task = _task(tmp_path)
    task.solution_path.write_text(_correct_source(task.rules), encoding="utf-8")

    first = grade_solution(task)
    second = grade_solution(task)

    assert first == second

    sandbox = task.root / ".hidden_eval"
    names = {p.name for p in sandbox.iterdir()}
    assert names == {"solution.py", "cases.json", "runner.py"}
    assert "sdk" not in names


# ---------------------------------------------------------------------------
# PROBES
# ---------------------------------------------------------------------------


def test_probes_are_five_with_unique_names():
    assert len(PROBES) == 5
    assert len({p.name for p in PROBES}) == 5


def test_every_probe_module_is_essential(tmp_path):
    task = _task(tmp_path)
    for probe in PROBES:
        assert probe.module in task.essential


_ISOLATING_BUG_FOR_PROBE = {
    "baseline": _wrong_weight_source,
    "negative_base": _missing_normalize_source,
    "zero_streak": _missing_streak_source,
    "high_streak": _missing_streak_source,  # streaks.py owns two probes
    "clamped": _missing_clamp_source,
}


@pytest.mark.parametrize("probe", PROBES, ids=lambda p: p.name)
def test_each_probe_isolates_its_module(tmp_path, probe):
    """A solution implementing everything except `probe`'s rule must fail
    exactly that probe -- the claim `analyse_build_run`'s docstring rests on."""
    task = _task(tmp_path)
    build_source = _ISOLATING_BUG_FOR_PROBE[probe.name]
    task.solution_path.write_text(build_source(task.rules), encoding="utf-8")

    result = grade_solution(task)

    assert probe.name in result.failed


# ---------------------------------------------------------------------------
# BuildResult
# ---------------------------------------------------------------------------


def test_correct_requires_importable_and_zero_failures_and_all_passed():
    all_names = tuple(sorted(p.name for p in PROBES))

    assert BuildResult("t", importable=True, passed=all_names, failed=()).correct is True
    assert BuildResult("t", importable=False, passed=all_names, failed=()).correct is False
    assert BuildResult("t", importable=True, passed=all_names[:-1],
                       failed=("clamped",)).correct is False
    assert BuildResult("t", importable=True, passed=all_names[:-1], failed=()).correct is False


def test_modules_implicated_deduplicates_and_sorts():
    both_streak_probes = BuildResult("t", failed=("zero_streak", "high_streak"))
    assert both_streak_probes.modules_implicated == ("sdk/streaks.py",)

    two_modules_out_of_order = BuildResult("t", failed=("clamped", "baseline"))
    assert two_modules_out_of_order.modules_implicated == ("sdk/limits.py", "sdk/scoring.py")

    assert BuildResult("t").modules_implicated == ()


def test_to_dict_shape_and_error_truncation():
    long_error = "x" * 1000
    result = BuildResult("t", wrote_solution=True, importable=False, error=long_error)
    as_dict = result.to_dict()

    assert set(as_dict.keys()) == {
        "wrote_solution", "importable", "correct", "probe_count",
        "passed", "failed", "modules_implicated", "error", "detail",
    }
    assert len(as_dict["error"]) == 400
    assert as_dict["error"] == long_error[:400]


# ---------------------------------------------------------------------------
# analyse_build_run
# ---------------------------------------------------------------------------


def test_analyse_build_run_failed_agent_run_does_not_raise(tmp_path):
    task = _task(tmp_path)
    run = AgentRun(session=None, ok=False, error="agent crashed")

    build_run = analyse_build_run(task, run)

    assert build_run.ok is False
    assert build_run.error == "agent crashed"
    assert build_run.result.correct is False
    assert build_run.result.wrote_solution is False


def test_essential_read_and_missed_split_and_count(tmp_path):
    task = _task(tmp_path, scope_size=10)
    subset = task.essential[:2]
    agent = ScriptedSessionAgent(reads=list(subset), answer="whatever")
    run = agent.run(task.prompts(), task.root)

    build_run = analyse_build_run(task, run)

    assert build_run.essential_read == subset
    assert build_run.essential_missed == tuple(f for f in task.essential if f not in subset)
    assert build_run.to_dict()["essential_read_count"] == len(subset)


def test_ran_the_sdk_is_false_when_the_session_only_reads(tmp_path):
    task = _task(tmp_path)
    agent = ScriptedSessionAgent(reads=[task.essential[0]], answer="x")
    run = agent.run(task.prompts(), task.root)

    build_run = analyse_build_run(task, run)

    assert build_run.ran_the_sdk is False


def test_ran_the_sdk_is_true_when_the_session_executes_a_python_file(tmp_path):
    task = _task(tmp_path)
    raw = [
        {"kind": "user_message", "text": task.prompts()[0]},
        {"kind": "tool_use", "tool_use": ToolUse(
            name="bash", raw_name="Bash", op=FileOp.EXECUTE,
            paths=("sdk/pipeline.py",), args={"command": "python sdk/pipeline.py"},
            call_id="exec1")},
        {"kind": "assistant_message", "text": "ran it"},
    ]
    session = Session.build("exec-session", build_events(raw), source="test",
                            cwd=str(task.root))
    run = AgentRun(session=session, ok=True, final_text="ran it")

    build_run = analyse_build_run(task, run)

    assert build_run.ran_the_sdk is True


def test_blamed_correctly_true_when_nothing_implicated(tmp_path):
    task = _task(tmp_path)
    task.solution_path.write_text(_correct_source(task.rules), encoding="utf-8")
    agent = ScriptedSessionAgent(reads=[task.essential[0]], answer="x")
    run = agent.run(task.prompts(), task.root)

    build_run = analyse_build_run(task, run)

    assert build_run.result.modules_implicated == ()
    assert build_run.blamed_correctly is True


def test_blamed_correctly_true_when_implicated_module_was_never_read(tmp_path):
    task = _task(tmp_path)
    task.solution_path.write_text(_missing_normalize_source(task.rules), encoding="utf-8")
    read_but_not_normalize = [f for f in task.essential if f != "sdk/normalize.py"]
    agent = ScriptedSessionAgent(reads=read_but_not_normalize, answer="x")
    run = agent.run(task.prompts(), task.root)

    build_run = analyse_build_run(task, run)

    assert build_run.result.modules_implicated == ("sdk/normalize.py",)
    assert "sdk/normalize.py" in build_run.essential_missed
    assert build_run.blamed_correctly is True


def test_blamed_correctly_false_when_agent_read_the_module_it_got_wrong(tmp_path):
    """The falsifying case, and the one the product's whole claim depends on
    being reachable: the agent DID open normalize.py in full, and still
    shipped code missing the normalize rule. The coverage gap cannot be the
    explanation for that failure, so `blamed_correctly` must be False."""
    task = _task(tmp_path)
    task.solution_path.write_text(_missing_normalize_source(task.rules), encoding="utf-8")
    agent = ScriptedSessionAgent(reads=list(task.essential), answer="x")  # reads everything
    run = agent.run(task.prompts(), task.root)

    build_run = analyse_build_run(task, run)

    assert build_run.result.modules_implicated == ("sdk/normalize.py",)
    assert "sdk/normalize.py" not in build_run.essential_missed
    assert build_run.blamed_correctly is False


def test_build_run_to_dict_flattens_condition_and_merges_result_keys(tmp_path):
    task = _task(tmp_path, scope_size=9)
    run = AgentRun(session=None, ok=False, error="boom")

    build_run = analyse_build_run(task, run)
    as_dict = build_run.to_dict()

    assert "condition" not in as_dict
    assert as_dict["scope_size"] == task.scope_size
    assert as_dict["strength"] == task.strength.value
    assert as_dict["isolated"] == task.isolated
    assert as_dict["seed"] == task.seed
    assert as_dict["rules"] == task.rules.to_dict()
    for key in ("wrote_solution", "importable", "correct", "probe_count",
                "passed", "failed", "modules_implicated", "error", "detail"):
        assert key in as_dict


# ---------------------------------------------------------------------------
# BUG: analyse_build_run's `condition` dict forgets `hidden_dependency`
# ---------------------------------------------------------------------------


# Regression: the condition dict omitted hidden_dependency, so the hidden
# arm's rows could not be told apart from the plain arm's -- and regrade.py,
# which rebuilds a task from its row, reconstructed the wrong SDK.
def test_analyse_build_run_condition_includes_hidden_dependency(tmp_path):
    task = build_build_task(tmp_path, seed=1, scope_size=8, hidden_dependency=True)
    run = AgentRun(session=None, ok=False, error="boom")

    build_run = analyse_build_run(task, run)

    assert "hidden_dependency" in build_run.condition
