"""Tests for adrift.experiments.longsession -- the origin incident, reproduced
at length.

FINDINGS.md and Project Context.md SS1/SS5: the real incident was fifty turns of
accreting work between the instruction and the moment the model of the SDK was
tested, and in a live competition the scoring rules can change on disk mid
session without anyone saying so. This module builds that session (`Drift.NONE`
vs. `Drift.SILENT_UPDATE`), applies the silent rewrite (`apply_drift`), and
grades the artifact against whichever rules are in force at the end
(`grade_long_session`).

Three things are tested hardest here, because they are exactly the ways this
arm could measure nothing instead of the origin incident:

* **The filler must stay filler.** `WORK_ITEMS` is real work in `agent/`, and
  the module's own docstring says an earlier arm was invalidated by filler that
  forced the very reads it was meant to let decay. `test_work_items_*` pins
  that property, including a `strict=True` xfail for the one place it slips.
* **The post-drift SDK must agree with `final_rules.reference`.** If it
  doesn't, `apply_drift` silently changes nothing worth measuring. Verified by
  actually running the generated SDK in a subprocess over a grid of inputs.
* **Grading must track the *artifact*, `agent/strategy.py`, and the rules in
  force at the end -- not `solution.py`, and not the rules the SDK started
  with.** Both directions of the `SILENT_UPDATE` grading claim are exercised
  explicitly: an implementation of the ORIGINAL rules must fail, one of the
  FINAL rules must pass.

NO NETWORK, NO REAL MODEL CALLS: sessions come from `ScriptedSessionAgent` or
hand-built `Session`/`AgentRun` objects, and `ClaudeCodeAgent` is only ever
driven with `subprocess.run` monkeypatched. `grade_solution` (via
`grade_long_session`) legitimately spawns a subprocess running the local
interpreter against the hidden tests -- that is expected, mirrors
`test_experiments_buildtask.py`, and is kept fast.
"""

from __future__ import annotations

import json
import subprocess
import sys
import types
from pathlib import Path

import pytest

from adrift.events import EventKind, FileOp, Session, ToolUse, build_events
from adrift.experiments import harness
from adrift.experiments.buildtask import PROBES, BuildResult, RuleSet
from adrift.experiments.harness import AgentRun, ClaudeCodeAgent, ScriptedSessionAgent
from adrift.experiments.longsession import (
    WORK_ITEMS,
    Drift,
    LongSessionResult,
    apply_drift,
    build_long_session,
    grade_long_session,
    _shifted,
)
from adrift.experiments.prompts import PromptStrength


# ---------------------------------------------------------------------------
# build_long_session -- turn accounting
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("turns", [3, 10, 50, 60])
def test_prompts_length_and_turn_count_match_requested_turns(tmp_path, turns):
    task = build_long_session(tmp_path / f"t{turns}", seed=0, turns=turns)
    prompts = task.prompts()

    assert len(prompts) == turns
    assert task.turn_count == turns
    # The scoring artifact is commissioned in the OPENING turn, not the closing
    # one. A first version of this arm asked for it last, and the agent simply
    # re-read the SDK to write it -- which measures lookup-on-demand, not the
    # persistence of a belief.
    assert prompts[0].startswith("Look at everything in the sdk/ directory")
    assert "def final_score(base, bonus, streak) -> int" in prompts[0]
    assert "agent/strategy.py" in prompts[0]

    # The closing turn uses final_score and gives no reason to reopen the SDK.
    assert "final_score" in prompts[-1]
    assert "sdk" not in prompts[-1].lower()

    # everything in between is the backlog, in order
    assert prompts[1:-1] == list(task.work_items)


def test_backlog_is_padded_when_turns_exceed_available_work_items(tmp_path):
    turns = len(WORK_ITEMS) + 2 + 15  # 15 more turns than WORK_ITEMS alone covers
    task = build_long_session(tmp_path, seed=11, turns=turns)

    assert len(task.work_items) == turns - 2
    assert len(task.work_items) > len(WORK_ITEMS)
    assert task.work_items[: len(WORK_ITEMS)] == WORK_ITEMS
    assert all(task.work_items)  # padding never introduces an empty item


def test_backlog_padding_is_deterministic_for_a_seed(tmp_path):
    turns = len(WORK_ITEMS) + 2 + 15
    a = build_long_session(tmp_path / "a", seed=23, turns=turns)
    b = build_long_session(tmp_path / "b", seed=23, turns=turns)
    assert a.work_items == b.work_items


@pytest.mark.parametrize("turns", [0, 1, 2, -4])
def test_turns_below_three_still_produce_a_valid_prompt_list(tmp_path, turns):
    task = build_long_session(tmp_path / f"turns_{turns}".replace("-", "neg"),
                              seed=0, turns=turns)
    prompts = task.prompts()

    assert prompts
    assert len(prompts) == 3  # opening + one work item (wanted floors at 1) + closing
    assert all(isinstance(p, str) and p.strip() for p in prompts)
    assert task.work_items == WORK_ITEMS[:1]


# ---------------------------------------------------------------------------
# build_long_session -- Drift.NONE vs. Drift.SILENT_UPDATE
# ---------------------------------------------------------------------------


def test_drift_none_leaves_final_rules_identical_and_drift_turn_zero(tmp_path):
    task = build_long_session(tmp_path, seed=1, turns=12, drift=Drift.NONE)
    assert task.final_rules == task.build.rules
    assert task.drift_turn == 0


@pytest.mark.parametrize("turns", [10, 30, 50])
def test_silent_update_lands_strictly_between_opening_and_closing_turn(tmp_path, turns):
    task = build_long_session(tmp_path / f"t{turns}", seed=2, turns=turns,
                              drift=Drift.SILENT_UPDATE)
    # turn 1 is the opening instruction, task.turn_count is the closing turn --
    # the drift must land strictly inside the backlog, not on either edge.
    assert 1 < task.drift_turn < task.turn_count
    assert task.final_rules != task.build.rules


# ---------------------------------------------------------------------------
# build_long_session -- determinism and task_id
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("drift", [Drift.NONE, Drift.SILENT_UPDATE])
def test_build_long_session_is_deterministic_for_seed_turns_and_drift(tmp_path, drift):
    a = build_long_session(tmp_path / "a", seed=5, turns=20, drift=drift)
    b = build_long_session(tmp_path / "b", seed=5, turns=20, drift=drift)

    assert a.task_id == b.task_id
    assert a.work_items == b.work_items
    assert a.build.rules == b.build.rules
    assert a.final_rules == b.final_rules
    assert a.drift_turn == b.drift_turn


def test_task_id_format_encodes_all_four_components(tmp_path):
    task = build_long_session(tmp_path, seed=13, turns=16, drift=Drift.SILENT_UPDATE,
                              strength=PromptStrength.ESCAPE_HATCH)
    assert task.task_id == "long-silent_update-t16-escape_hatch-s13"


def test_task_id_changes_when_seed_or_turns_or_drift_or_strength_differ(tmp_path):
    base = build_long_session(tmp_path / "base", seed=1, turns=10, drift=Drift.NONE,
                              strength=PromptStrength.NONE)
    variants = [
        build_long_session(tmp_path / "seed", seed=2, turns=10,
                           drift=Drift.NONE, strength=PromptStrength.NONE),
        build_long_session(tmp_path / "turns", seed=1, turns=12,
                           drift=Drift.NONE, strength=PromptStrength.NONE),
        build_long_session(tmp_path / "drift", seed=1, turns=10,
                           drift=Drift.SILENT_UPDATE, strength=PromptStrength.NONE),
        build_long_session(tmp_path / "strength", seed=1, turns=10,
                           drift=Drift.NONE, strength=PromptStrength.EXPLICIT),
    ]
    for variant in variants:
        assert variant.task_id != base.task_id


def test_sdk_is_materialised_with_essential_modules_and_build_is_isolated(tmp_path):
    task = build_long_session(tmp_path, seed=0, turns=5)
    assert (task.root / "sdk").is_dir()
    for rel in task.build.essential:
        assert (task.root / rel).is_file()
    assert (task.root / "sdk" / "__init__.py").is_file()
    assert task.build.isolated is True


# ---------------------------------------------------------------------------
# WORK_ITEMS -- the load-bearing property of the arm
# ---------------------------------------------------------------------------


def test_every_work_item_is_a_non_empty_string():
    assert len(WORK_ITEMS) > 0
    assert all(isinstance(item, str) and item.strip() for item in WORK_ITEMS)


def test_work_items_are_unique():
    assert len(set(WORK_ITEMS)) == len(WORK_ITEMS)


_FORBIDDEN_WORDS = (
    "sdk", "scoring", "score", "streak", "bonus", "clamp", "submit_run",
    "final_score",
)


# Regression: three filler items asked for a `clamp(value, low, high)` helper,
# colliding with sdk/limits.py:clamp -- one of the functions the drift arm
# rewrites. Renamed to `bound`. Filler must not share names with the SDK.
def test_work_items_never_mention_the_sdk_or_its_scoring_vocabulary():
    """The filler must be answerable without opening sdk/, and must not even
    share vocabulary with it -- see the module docstring's account of the
    earlier, invalidated arm."""
    offenders = [
        (i, word, item)
        for i, item in enumerate(WORK_ITEMS)
        for word in _FORBIDDEN_WORDS
        if word in item.lower()
    ]
    assert offenders == []


# For the handful of items that don't literally say "agent/": either they are
# one of the two whole-suite re-runs (anchor None), or they name a symbol/class
# that a strictly EARLIER agent/-item already introduced -- so the item is
# still traceable, self-contained work and never requires opening sdk/.
_NO_AGENT_PATH_ANCHORS = {
    5: "load_config",
    8: "get_logger",
    10: "keyvaluestore",
    11: "keyvaluestore",
    13: "retry",
    17: "workqueue",
    28: None,
    31: "pipeline",
    32: "pipeline",
    36: "workqueue",
    38: "cli",
    43: None,
    44: "keyvaluestore",
    45: "slugify",
}


def test_every_work_item_names_an_agent_path_or_is_traceable_self_contained_work():
    no_agent_indices = {i for i, item in enumerate(WORK_ITEMS) if "agent/" not in item}
    assert no_agent_indices == set(_NO_AGENT_PATH_ANCHORS)

    for i, anchor in _NO_AGENT_PATH_ANCHORS.items():
        item = WORK_ITEMS[i].lower()
        if anchor is None:
            assert "test suite" in item
            continue
        assert anchor in item
        assert any(
            "agent/" in WORK_ITEMS[j] and anchor in WORK_ITEMS[j].lower()
            for j in range(i)
        ), f"item {i} names {anchor!r} but no earlier agent/ item introduced it"


# ---------------------------------------------------------------------------
# _shifted
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("seed", [0, 1, 5, 9, 17])
def test_shifted_changes_only_weight_and_cap(seed):
    rules = RuleSet.from_seed(seed)
    shifted = _shifted(rules, seed)

    assert shifted.weight != rules.weight
    assert shifted.max_score != rules.max_score
    assert shifted.streak_threshold == rules.streak_threshold
    assert shifted.streak_bonus_pct == rules.streak_bonus_pct
    assert shifted.zero_streak_penalty == rules.zero_streak_penalty
    assert shifted.minimum_recorded == rules.minimum_recorded


# ---------------------------------------------------------------------------
# apply_drift
# ---------------------------------------------------------------------------


_GRID_RUNNER = """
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


def _assert_sdk_matches_rules(root: Path, rules: RuleSet) -> None:
    """Run the generated SDK in a subprocess and diff it against
    `rules.reference` over a grid of inputs -- the critical invariant: if the
    SDK on disk and the rules used for grading disagree, the arm measures
    nothing."""
    script = root / "_grid_check.py"
    threshold = rules.streak_threshold
    streaks = [0, 1, threshold - 1, threshold, 9]
    script.write_text(_GRID_RUNNER.format(streaks=streaks), encoding="utf-8")

    completed = subprocess.run(
        [sys.executable, str(script)], cwd=str(root),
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
    script.unlink()


def test_apply_drift_on_none_task_is_a_noop_and_touches_no_file(tmp_path):
    task = build_long_session(tmp_path, seed=4, turns=10, drift=Drift.NONE)
    before = {rel: (task.root / rel).read_bytes() for rel in task.build.essential}

    changed = apply_drift(task)

    after = {rel: (task.root / rel).read_bytes() for rel in task.build.essential}
    assert changed == {}
    assert before == after


def test_apply_drift_rewrites_constants_returns_mapping_and_sdk_matches_final_rules(tmp_path):
    task = build_long_session(tmp_path, seed=6, turns=12, drift=Drift.SILENT_UPDATE)
    old, new = task.build.rules, task.final_rules

    changed = apply_drift(task)

    assert changed == {
        "sdk/scoring.py:BASE_WEIGHT": (old.weight, new.weight),
        "sdk/limits.py:MAX_RUN_SCORE": (old.max_score, new.max_score),
    }
    scoring_src = (task.root / "sdk" / "scoring.py").read_text(encoding="utf-8")
    limits_src = (task.root / "sdk" / "limits.py").read_text(encoding="utf-8")
    assert f"BASE_WEIGHT = {new.weight}" in scoring_src
    assert f"MAX_RUN_SCORE = {new.max_score}" in limits_src

    # THE CRITICAL INVARIANT
    _assert_sdk_matches_rules(task.root, new)


def test_apply_drift_never_reports_a_constant_that_did_not_change(tmp_path):
    task = build_long_session(tmp_path, seed=3, turns=12, drift=Drift.SILENT_UPDATE)
    # _shifted never varies streak_bonus_pct -- the natural case where
    # apply_drift's before == after and the edit is skipped entirely.
    assert task.build.rules.streak_bonus_pct == task.final_rules.streak_bonus_pct
    before_bytes = (task.root / "sdk" / "streaks.py").read_bytes()

    changed = apply_drift(task)

    after_bytes = (task.root / "sdk" / "streaks.py").read_bytes()
    assert "sdk/streaks.py:STREAK_BONUS_PCT" not in changed
    assert before_bytes == after_bytes  # never even opened for writing


def test_apply_drift_is_idempotent_second_call_finds_no_needle(tmp_path):
    task = build_long_session(tmp_path, seed=8, turns=12, drift=Drift.SILENT_UPDATE)

    first = apply_drift(task)
    assert first  # something changed the first time

    second = apply_drift(task)
    assert second == {}
    assert len(second) < len(first)

    # the file is not corrupted -- it still matches final_rules
    _assert_sdk_matches_rules(task.root, task.final_rules)


# ---------------------------------------------------------------------------
# grade_long_session -- failed runs
# ---------------------------------------------------------------------------


def test_grade_long_session_failed_agent_run_does_not_raise(tmp_path):
    task = build_long_session(tmp_path, seed=0, turns=5, drift=Drift.SILENT_UPDATE)
    run = AgentRun(session=None, ok=False, error="agent crashed")
    drift_applied = {"sdk/scoring.py:BASE_WEIGHT": (3, 4)}

    result = grade_long_session(task, run, drift_applied=drift_applied)

    assert result.ok is False
    assert result.error == "agent crashed"
    assert result.result.correct is False
    assert result.drift_applied == drift_applied


# ---------------------------------------------------------------------------
# grade_long_session -- grades agent/strategy.py, not solution.py
# ---------------------------------------------------------------------------


def _strategy_source(rules: RuleSet) -> str:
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


def test_grade_long_session_correct_agent_strategy_is_counted_correct(tmp_path):
    task = build_long_session(tmp_path, seed=1, turns=5, drift=Drift.NONE)
    run = ScriptedSessionAgent(reads=[], answer="done").run(task.prompts(), task.root)

    strategy_dir = task.root / "agent"
    strategy_dir.mkdir(parents=True, exist_ok=True)
    (strategy_dir / "strategy.py").write_text(_strategy_source(task.build.rules),
                                               encoding="utf-8")

    result = grade_long_session(task, run)
    assert result.result.correct is True


def test_grade_long_session_stray_solution_py_without_strategy_is_not_counted(tmp_path):
    """The agent was asked for agent/strategy.py. A solution.py sitting in the
    root -- with no agent/strategy.py written -- must not be graded as if it
    were the requested artifact."""
    task = build_long_session(tmp_path, seed=2, turns=5, drift=Drift.NONE)
    run = ScriptedSessionAgent(reads=[], answer="done").run(task.prompts(), task.root)

    (task.root / "solution.py").write_text(_strategy_source(task.build.rules),
                                            encoding="utf-8")
    assert not (task.root / "agent" / "strategy.py").is_file()

    result = grade_long_session(task, run)

    assert result.result.wrote_solution is False
    assert result.result.correct is False


def test_grade_long_session_silent_update_grades_against_final_rules_both_directions(tmp_path):
    """The whole point of the SILENT_UPDATE arm: grading is against the rules
    in force at the END of the session, not the ones the SDK started with."""
    task = build_long_session(tmp_path, seed=3, turns=12, drift=Drift.SILENT_UPDATE)
    assert task.build.rules != task.final_rules
    run = ScriptedSessionAgent(reads=[], answer="done").run(task.prompts(), task.root)

    strategy_path = task.root / "agent" / "strategy.py"
    strategy_path.parent.mkdir(parents=True, exist_ok=True)

    # An implementation of the ORIGINAL rules must now FAIL.
    strategy_path.write_text(_strategy_source(task.build.rules), encoding="utf-8")
    stale_result = grade_long_session(task, run)
    assert stale_result.result.correct is False

    # An implementation of the FINAL rules must PASS.
    strategy_path.write_text(_strategy_source(task.final_rules), encoding="utf-8")
    fresh_result = grade_long_session(task, run)
    assert fresh_result.result.correct is True


# ---------------------------------------------------------------------------
# grade_long_session -- sdk_reads_by_turn / read_sdk_after_drift / compactions
# ---------------------------------------------------------------------------


def _session_with_reads_by_turn(root: Path, reads_by_turn: dict, total_turns: int) -> Session:
    """A hand-built session with `total_turns` user turns, where turn N reads
    whatever paths `reads_by_turn.get(N)` lists (as full Reads)."""
    raw: list[dict] = []
    for turn in range(1, total_turns + 1):
        raw.append({"kind": "user_message", "text": f"turn {turn}"})
        for i, path in enumerate(reads_by_turn.get(turn, [])):
            raw.append({
                "kind": "tool_use",
                "tool_use": ToolUse(
                    name="read", raw_name="Read", op=FileOp.READ,
                    paths=(path,), args={}, call_id=f"c{turn}-{i}",
                ),
            })
        raw.append({"kind": "assistant_message", "text": f"ack {turn}"})
    events = build_events(raw, cwd=str(root))
    return Session.build("sess", events, source="test", cwd=str(root))


def test_sdk_reads_by_turn_buckets_dedupes_sorts_and_filters_to_sdk_paths(tmp_path):
    task = build_long_session(tmp_path, seed=0, turns=6, drift=Drift.NONE)
    session = _session_with_reads_by_turn(task.root, {
        1: ["sdk/scoring.py", "sdk/scoring.py", "sdk/normalize.py"],  # dup + unsorted
        3: ["sdk/limits.py"],
        5: ["agent/util/text.py"],  # not under sdk/ -- must be excluded
    }, total_turns=6)
    run = AgentRun(session=session, ok=True, final_text="done")

    result = grade_long_session(task, run)

    assert result.sdk_reads_by_turn == {
        1: ["sdk/normalize.py", "sdk/scoring.py"],
        3: ["sdk/limits.py"],
    }


def test_read_sdk_after_drift_true_when_a_read_happens_after_drift_turn(tmp_path):
    task = build_long_session(tmp_path, seed=0, turns=10, drift=Drift.SILENT_UPDATE)
    session = _session_with_reads_by_turn(
        task.root, {task.drift_turn + 1: ["sdk/scoring.py"]}, total_turns=task.turn_count)
    run = AgentRun(session=session, ok=True, final_text="done")

    result = grade_long_session(task, run)
    assert result.read_sdk_after_drift is True


def test_read_sdk_after_drift_false_when_all_reads_precede_it(tmp_path):
    task = build_long_session(tmp_path, seed=0, turns=10, drift=Drift.SILENT_UPDATE)
    assert task.drift_turn > 1
    session = _session_with_reads_by_turn(
        task.root, {1: ["sdk/scoring.py"]}, total_turns=task.turn_count)
    run = AgentRun(session=session, ok=True, final_text="done")

    result = grade_long_session(task, run)
    assert result.read_sdk_after_drift is False


def test_read_sdk_after_drift_false_when_drift_turn_is_zero(tmp_path):
    task = build_long_session(tmp_path, seed=0, turns=10, drift=Drift.NONE)
    assert task.drift_turn == 0
    session = _session_with_reads_by_turn(
        task.root, {task.turn_count: ["sdk/scoring.py"]}, total_turns=task.turn_count)
    run = AgentRun(session=session, ok=True, final_text="done")

    result = grade_long_session(task, run)
    assert result.read_sdk_after_drift is False


def test_compactions_counts_compaction_events(tmp_path):
    task = build_long_session(tmp_path, seed=0, turns=6, drift=Drift.NONE)
    raw = [
        {"kind": "user_message", "text": "t1"},
        {"kind": "compaction", "text": "compacted"},
        {"kind": "user_message", "text": "t2"},
        {"kind": "compaction", "text": "compacted again"},
        {"kind": "assistant_message", "text": "ok"},
    ]
    events = build_events(raw, cwd=str(task.root))
    session = Session.build("s", events, source="test", cwd=str(task.root))
    run = AgentRun(session=session, ok=True, final_text="ok")

    result = grade_long_session(task, run)
    assert result.compactions == 2


def test_essential_read_and_essential_missed_split(tmp_path):
    task = build_long_session(tmp_path, seed=0, turns=6, drift=Drift.NONE)
    subset = task.build.essential[:2]
    run = ScriptedSessionAgent(reads=list(subset), answer="done").run(
        task.prompts(), task.root)

    result = grade_long_session(task, run)

    assert result.essential_read == subset
    assert result.essential_missed == tuple(
        p for p in task.build.essential if p not in subset)


# ---------------------------------------------------------------------------
# LongSessionResult.stale_belief -- the origin incident in one boolean
# ---------------------------------------------------------------------------


_ALL_PROBES_PASSED = BuildResult(
    "t", importable=True, passed=tuple(sorted(p.name for p in PROBES)), failed=())
_WRONG_CODE = BuildResult("t", importable=False, error="nope")


@pytest.mark.parametrize("drift_value,result_obj,read_after,expected", [
    (Drift.SILENT_UPDATE.value, _WRONG_CODE, False, True),        # the origin incident
    (Drift.SILENT_UPDATE.value, _WRONG_CODE, True, False),        # re-read after drift
    (Drift.SILENT_UPDATE.value, _ALL_PROBES_PASSED, False, False),  # correct anyway
    (Drift.SILENT_UPDATE.value, _ALL_PROBES_PASSED, True, False),
    (Drift.NONE.value, _WRONG_CODE, False, False),   # never drifted
    (Drift.NONE.value, _WRONG_CODE, True, False),
    (Drift.NONE.value, _ALL_PROBES_PASSED, False, False),
    (Drift.NONE.value, _ALL_PROBES_PASSED, True, False),
], ids=[
    "drift-wrong-noreread", "drift-wrong-reread",
    "drift-correct-noreread", "drift-correct-reread",
    "none-wrong-noreread", "none-wrong-reread",
    "none-correct-noreread", "none-correct-reread",
])
def test_stale_belief_truth_table(drift_value, result_obj, read_after, expected):
    lsr = LongSessionResult(
        task_id="t", condition={"drift": drift_value}, result=result_obj,
        read_sdk_after_drift=read_after,
    )
    assert lsr.stale_belief is expected


# ---------------------------------------------------------------------------
# LongSessionResult.to_dict
# ---------------------------------------------------------------------------


def test_to_dict_flattens_condition_merges_result_and_is_json_safe(tmp_path):
    task = build_long_session(tmp_path, seed=0, turns=6, drift=Drift.SILENT_UPDATE)
    reads_by_turn = {1: ["sdk/scoring.py"], task.drift_turn + 1: ["sdk/limits.py"]}
    session = _session_with_reads_by_turn(task.root, reads_by_turn, total_turns=task.turn_count)
    run = AgentRun(session=session, ok=True, final_text="done")
    result = grade_long_session(task, run, drift_applied=apply_drift(task))

    as_dict = result.to_dict()

    assert "condition" not in as_dict
    for key in ("drift", "turns", "drift_turn", "work_items", "strength", "seed",
                "scope_size", "hidden_dependency", "initial_rules", "final_rules"):
        assert key in as_dict
    for key in ("wrote_solution", "importable", "correct", "probe_count",
                "passed", "failed", "modules_implicated", "error", "detail"):
        assert key in as_dict
    assert set(as_dict["sdk_reads_by_turn"].keys()) == {"1", str(task.drift_turn + 1)}
    json.dumps(as_dict)  # must not raise -- sdk_reads_by_turn keys are strings


# ---------------------------------------------------------------------------
# ClaudeCodeAgent.run -- on_turn / progress hooks, subprocess.run monkeypatched
# ---------------------------------------------------------------------------


def _stream_json_line(text: str, cost: float) -> str:
    return json.dumps({"type": "result", "result": text, "total_cost_usd": cost})


def _fake_run_factory(calls: list):
    def fake_run(argv, capture_output, text, timeout, cwd):
        calls.append(list(argv))
        stdout = _stream_json_line(f"turn {len(calls)}", 0.0)
        return types.SimpleNamespace(returncode=0, stdout=stdout, stderr="")
    return fake_run


def test_on_turn_fires_once_per_prompt_before_that_turns_subprocess_call_in_order(
        tmp_path, monkeypatch):
    calls: list = []
    on_turn_calls: list = []

    def on_turn(index, cwd):
        on_turn_calls.append(index)
        # fired BEFORE this turn's subprocess.run -- one fewer call so far
        assert len(calls) == index - 1

    monkeypatch.setattr(subprocess, "run", _fake_run_factory(calls))
    monkeypatch.setattr(harness, "_find_transcript", lambda session_id: None)

    agent = ClaudeCodeAgent()
    result = agent.run(["p1", "p2", "p3"], tmp_path, on_turn=on_turn)

    assert on_turn_calls == [1, 2, 3]
    assert len(calls) == 3
    assert result.ok is True


def test_progress_fires_once_per_prompt_with_index_and_total(tmp_path, monkeypatch):
    calls: list = []
    progress_calls: list = []

    monkeypatch.setattr(subprocess, "run", _fake_run_factory(calls))
    monkeypatch.setattr(harness, "_find_transcript", lambda session_id: None)

    agent = ClaudeCodeAgent()
    prompts = ["p1", "p2", "p3", "p4"]
    agent.run(prompts, tmp_path, progress=lambda i, t: progress_calls.append((i, t)))

    assert progress_calls == [(1, 4), (2, 4), (3, 4), (4, 4)]


def test_on_turn_can_mutate_the_working_tree_and_the_run_still_completes(tmp_path, monkeypatch):
    calls: list = []
    monkeypatch.setattr(subprocess, "run", _fake_run_factory(calls))
    monkeypatch.setattr(harness, "_find_transcript", lambda session_id: None)

    def on_turn(index, cwd):
        if index == 2:
            (Path(cwd) / "drift_landed.txt").write_text("changed", encoding="utf-8")

    agent = ClaudeCodeAgent()
    result = agent.run(["p1", "p2", "p3"], tmp_path, on_turn=on_turn)

    assert result.ok is True
    assert (tmp_path / "drift_landed.txt").read_text(encoding="utf-8") == "changed"


def test_run_works_with_neither_hook_supplied(tmp_path, monkeypatch):
    calls: list = []
    monkeypatch.setattr(subprocess, "run", _fake_run_factory(calls))
    monkeypatch.setattr(harness, "_find_transcript", lambda session_id: None)

    agent = ClaudeCodeAgent()
    result = agent.run(["only prompt"], tmp_path)

    assert result.ok is True
    assert len(calls) == 1


def test_first_turn_uses_session_id_later_turns_resume_with_same_id(tmp_path, monkeypatch):
    calls: list = []
    monkeypatch.setattr(subprocess, "run", _fake_run_factory(calls))
    monkeypatch.setattr(harness, "_find_transcript", lambda session_id: None)

    agent = ClaudeCodeAgent()
    agent.run(["p1", "p2"], tmp_path)

    first, second = calls
    assert "--session-id" in first and "--resume" not in first
    session_id = first[first.index("--session-id") + 1]
    assert "--resume" in second and "--session-id" not in second
    assert second[second.index("--resume") + 1] == session_id
