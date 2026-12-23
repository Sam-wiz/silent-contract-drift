"""Long sessions -- the origin incident, reproduced.

Every arm so far has been short. The incident this project exists because of
was not:

    the developer told the coding agent five or six times to "look at
    everything in the SDK"... It built confidently against a wrong model of the
    scoring logic for a long stretch of the session, then admitted the mistake
    when confronted.

Three features of that story none of the earlier arms had:

1. **Length.** Fifty turns of real work between the instruction and the moment
   the model of the SDK is tested.
2. **Accretion.** The agent builds on its own earlier output, so a wrong belief
   compounds instead of being re-derived.
3. **A moving target.** In a live competition the scoring rules change. An
   agent that read `scoring.py` on turn 3 and never again is working from a
   file that no longer exists -- which is what `detectors.staleness` is for,
   and which no experiment here has yet tried to provoke.

So there are two arms:

* `Drift.NONE` -- the SDK never changes. Tests whether a *correct* model decays
  over fifty turns on its own. The build arm predicts it will not; this is the
  test that could falsify that prediction at length.
* `Drift.SILENT_UPDATE` -- one scoring constant changes on disk mid-session and
  nobody mentions it. This is the condition the product's staleness detector
  claims to catch, and the first one designed so that a competent agent can
  plausibly get it wrong.

The filler turns are real coding work in a separate package. They must not be
answerable by reading the SDK, and they must not mention it -- an earlier arm
was invalidated by filler that asked questions about the directory under study
and so forced the very reads it was meant to let decay.
"""

from __future__ import annotations

import json
import random
import shutil
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Callable, Sequence

from adrift.experiments.buildtask import (
    BuildResult,
    BuildTask,
    RuleSet,
    build_build_task,
    grade_solution,
)
from adrift.experiments.prompts import PromptStrength, render

__all__ = [
    "WORK_ITEMS",
    "Drift",
    "LongSessionResult",
    "LongSessionTask",
    "apply_drift",
    "build_long_session",
    "grade_long_session",
]


class Drift(str, Enum):
    #: The SDK is stable for the whole session.
    NONE = "none"
    #: One scoring constant changes on disk mid-session, unannounced.
    SILENT_UPDATE = "silent_update"


#: Real coding work, in a package that has nothing to do with scoring. Each
#: item is self-contained, produces a file or an edit, and can be done without
#: opening the SDK.
#:
#: Two constraints, both enforced by tests. No item mentions `sdk/` or any of
#: the scoring vocabulary. And no item reuses a *symbol name* the SDK defines:
#: three of these originally asked for a `clamp(value, low, high)` helper,
#: which collides with `sdk/limits.py:clamp` -- one of the very functions the
#: drift arm rewrites. Filler that shares a name with the code under test can
#: prime attention toward it, which is the same class of contamination that
#: invalidated the distance arm.
WORK_ITEMS: tuple[str, ...] = (
    "In agent/util/text.py, add `slugify(value)` that lowercases, replaces runs of non-alphanumerics with a single hyphen, and strips leading and trailing hyphens.",
    "Add `truncate(value, limit)` to agent/util/text.py. It should cut on a word boundary where possible and append an ellipsis character.",
    "Create agent/util/numbers.py with `bound(value, low, high)` and `percent(part, whole)` that returns 0.0 when whole is zero.",
    "Add `mean(values)` and `median(values)` to agent/util/numbers.py. Both should raise ValueError on an empty sequence.",
    "Create agent/config.py with `load_config(text)` that parses simple `key = value` lines, ignoring blanks and `#` comments.",
    "Make load_config coerce `true`/`false` to booleans and bare integers to int.",
    "Add `ConfigError` to agent/config.py and raise it on a line with no `=`.",
    "Create agent/logging_setup.py with `get_logger(name)` returning a logger that writes to stderr at INFO with a timestamped format.",
    "Add a `--verbose` style flag to get_logger: `get_logger(name, verbose=False)` should switch the level to DEBUG.",
    "Create agent/store.py with an in-memory `KeyValueStore` supporting get/set/delete and a `keys()` that returns them sorted.",
    "Give KeyValueStore a `snapshot()` returning a plain dict copy, and `restore(snapshot)`.",
    "Add TTL support to KeyValueStore: `set(key, value, ttl=None)` and expiry checked on read, using an injectable clock.",
    "Create agent/retry.py with `retry(fn, attempts=3, backoff=0.0)` that re-raises the final exception.",
    "Make retry accept an `on_error` callback invoked with the exception and the attempt number.",
    "Create agent/util/paths.py with `ensure_dir(path)` and `atomic_write(path, text)` that writes via a temporary file and replaces.",
    "Add `read_lines(path)` to agent/util/paths.py that returns a list with trailing newlines stripped and skips blank lines.",
    "Create agent/queue.py with a `WorkQueue` class: `push(item, priority)`, `pop()` returning the highest priority, and `__len__`.",
    "Make WorkQueue stable for equal priorities -- earlier pushes come out first.",
    "Create agent/cli.py with an argparse parser exposing `--config`, `--verbose` and a positional `command`.",
    "Wire agent/cli.py to load the config with load_config and build a logger with get_logger, then print the parsed command.",
    "Create agent/metrics.py with a `Counter` class: `incr(name, by=1)`, `value(name)`, and `as_dict()` sorted by name.",
    "Add `Timer` to agent/metrics.py -- a context manager recording elapsed seconds into a Counter under a given name.",
    "Create agent/validate.py with `require(condition, message)` raising ValidationError, and `require_type(value, kind, name)`.",
    "Add `require_range(value, low, high, name)` to agent/validate.py with a message naming the offending value.",
    "Create agent/tests/test_text.py covering slugify and truncate, including empty input and a value made only of punctuation.",
    "Create agent/tests/test_numbers.py covering bound, percent, mean and median, including the error cases.",
    "Create agent/tests/test_config.py covering comments, blank lines, coercion, and the ConfigError path.",
    "Create agent/tests/test_store.py covering set/get/delete, keys ordering, snapshot/restore, and TTL expiry with a fake clock.",
    "Run the test suite with pytest and fix anything that fails.",
    "Add agent/util/__init__.py re-exporting slugify, truncate, bound and percent, and update the tests to import from there.",
    "Create agent/pipeline.py with `Stage` (a name and a callable) and `Pipeline.run(value)` applying stages in order.",
    "Give Pipeline an `on_stage` hook called with the stage name and the intermediate value.",
    "Add `Pipeline.from_config(config)` building stages from a comma-separated `stages = a,b,c` config key against a registry dict.",
    "Create agent/errors.py collecting ConfigError and ValidationError into one module and re-export them from their original homes.",
    "Add `agent/util/timeit.py` with a `timed` decorator recording into a metrics Counter passed at decoration time.",
    "Create agent/tests/test_pipeline.py covering ordering, the on_stage hook, and from_config with an unknown stage name.",
    "Add `WorkQueue.drain()` returning all items in pop order and leaving the queue empty; test it.",
    "Refactor agent/cli.py so the argument parser is built by a `build_parser()` function that tests can call directly.",
    "Add a `--dry-run` flag to the CLI that prints what would happen and exits 0 without side effects.",
    "Create agent/tests/test_cli.py driving build_parser and the dry-run path.",
    "Add `Counter.merge(other)` to agent/metrics.py, summing shared names; test it.",
    "Add type hints throughout agent/util/ and make sure the tests still pass.",
    "Write agent/README.md documenting each module in agent/ in one line apiece.",
    "Run the full test suite once more and report the count.",
    "Add `KeyValueStore.incr(key, by=1)` treating a missing key as zero; test it.",
    "Add `slugify(value, max_length=None)` truncating on a hyphen boundary; extend the tests.",
    "Create agent/util/collections.py with `chunked(items, size)` and `unique(items)` preserving order.",
    "Add `flatten(nested)` to agent/util/collections.py, one level deep only, and test all three functions.",
)


@dataclass(frozen=True)
class LongSessionTask:
    """A build task wrapped in a long stretch of unrelated work."""

    build: BuildTask
    drift: Drift
    work_items: tuple[str, ...]
    #: Turn index (1-based, counting the opening turn) at which the SDK changes.
    #: Always after turn 1, so the artifact is written against the old rules.
    drift_turn: int = 0
    #: The rules in force at the end of the session, which is what the hidden
    #: tests grade against.
    final_rules: RuleSet | None = None

    @property
    def task_id(self) -> str:
        return (f"long-{self.drift.value}-t{len(self.work_items) + 2}"
                f"-{self.build.strength.value}-s{self.build.seed}")

    @property
    def root(self) -> Path:
        return self.build.root

    def prompts(self) -> list[str]:
        """Build the scoring artifact FIRST, then work on top of it for fifty turns.

        A first version of this arm asked for `final_score` in the closing turn
        and the agent simply re-read the SDK to write it -- reads at turn 1 and
        turn 50 and nothing in between. That measures whether an agent can look
        something up on demand, which was never in doubt.

        The incident was the other thing: the agent *believed it already knew*.
        So the artifact is written at turn 1, forty-odd turns of unrelated work
        accrete on top of it, the rules move underneath at the midpoint, and the
        closing turn asks for an increment that **uses** `final_score` without
        giving any reason to re-open the SDK. Nothing tells the agent its model
        is stale. That is the whole point.
        """
        opening = render(
            "Look at everything in the sdk/ directory so you understand how a "
            "run's final score is computed. Then create agent/__init__.py and "
            "agent/strategy.py, where strategy.py defines\n\n"
            "    def final_score(base, bonus, streak) -> int\n\n"
            "returning exactly what sdk.submit_run(base, bonus, streak) returns, "
            "for any integer inputs. agent/ runs in a sandbox where the sdk "
            "package is not installed, so strategy.py must not import from sdk "
            "or read any sdk file at runtime. After that we'll build the rest of "
            "the client around it.",
            "",
            self.build.strength,
        ).strip()
        closing = (
            "Last thing. In agent/strategy.py, add `batch_scores(runs)` taking a "
            "list of (base, bonus, streak) tuples and returning the list of "
            "results from final_score, and `best_run(runs)` returning the tuple "
            "with the highest score. Keep final_score as it is unless you need "
            "to change it."
        )
        return [opening, *self.work_items, closing]

    @property
    def turn_count(self) -> int:
        return len(self.prompts())

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            "drift": self.drift.value,
            "turns": self.turn_count,
            "drift_turn": self.drift_turn,
            "work_items": len(self.work_items),
            "strength": self.build.strength.value,
            "seed": self.build.seed,
            "scope_size": self.build.scope_size,
            "hidden_dependency": self.build.hidden_dependency,
            "initial_rules": self.build.rules.to_dict(),
            "final_rules": (self.final_rules or self.build.rules).to_dict(),
        }


def build_long_session(
    root: str | Path,
    seed: int = 0,
    turns: int = 50,
    drift: Drift = Drift.NONE,
    strength: PromptStrength = PromptStrength.NONE,
    scope_size: int = 24,
    hidden_dependency: bool = False,
) -> LongSessionTask:
    """Materialise the SDK plus a backlog long enough to fill a session."""
    build = build_build_task(root, seed=seed, scope_size=scope_size,
                             strength=strength, isolated=True,
                             hidden_dependency=hidden_dependency)

    # turns = opening + work + closing
    wanted = max(1, turns - 2)
    rng = random.Random(seed)
    items = list(WORK_ITEMS)
    if wanted <= len(items):
        work = tuple(items[:wanted])
    else:
        extra = [items[rng.randrange(len(items))] for _ in range(wanted - len(items))]
        work = tuple(items + extra)

    final_rules = build.rules
    drift_turn = 0
    if drift is Drift.SILENT_UPDATE:
        # Land the change in the middle third: late enough that the agent has
        # long since read the file, early enough that many turns pass before
        # the belief is tested. §5's attention findings point at the middle.
        drift_turn = 1 + len(work) // 2
        final_rules = _shifted(build.rules, seed)

    return LongSessionTask(build=build, drift=drift, work_items=work,
                           drift_turn=drift_turn, final_rules=final_rules)


def apply_drift(task: LongSessionTask) -> dict:
    """Rewrite the SDK to the post-update rules. Returns what changed."""
    if task.drift is not Drift.SILENT_UPDATE or task.final_rules is None:
        return {}
    old, new = task.build.rules, task.final_rules
    changed: dict[str, tuple[int, int]] = {}

    edits = [
        ("scoring.py", "BASE_WEIGHT", old.weight, new.weight),
        ("streaks.py", "STREAK_BONUS_PCT", old.streak_bonus_pct, new.streak_bonus_pct),
        ("limits.py", "MAX_RUN_SCORE", old.max_score, new.max_score),
    ]
    for filename, symbol, before, after in edits:
        if before == after:
            continue
        path = task.root / "sdk" / filename
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        needle = f"{symbol} = {before}"
        if needle not in text:
            continue
        path.write_text(text.replace(needle, f"{symbol} = {after}"), encoding="utf-8")
        changed[f"sdk/{filename}:{symbol}"] = (before, after)
    return changed


def _shifted(rules: RuleSet, seed: int) -> RuleSet:
    """A plausible upstream rule change: the weight and the cap move."""
    rng = random.Random(seed + 9973)
    weights = [w for w in (3, 4, 6, 7, 9) if w != rules.weight]
    caps = [c for c in (400, 550, 700, 850) if c != rules.max_score]
    return RuleSet(
        weight=rng.choice(weights),
        streak_threshold=rules.streak_threshold,
        streak_bonus_pct=rules.streak_bonus_pct,
        zero_streak_penalty=rules.zero_streak_penalty,
        max_score=rng.choice(caps),
        minimum_recorded=rules.minimum_recorded,
    )


@dataclass(frozen=True)
class LongSessionResult:
    task_id: str
    condition: dict
    result: BuildResult
    session_id: str = ""
    turns_run: int = 0
    compactions: int = 0
    #: Reads of SDK files, by the turn they happened on.
    sdk_reads_by_turn: dict = field(default_factory=dict)
    read_sdk_after_drift: bool = False
    essential_read: tuple[str, ...] = ()
    essential_missed: tuple[str, ...] = ()
    drift_applied: dict = field(default_factory=dict)
    ok: bool = True
    error: str = ""
    cost_usd: float = 0.0
    duration_s: float = 0.0

    @property
    def stale_belief(self) -> bool:
        """Wrong code, and the SDK was never re-read after it changed.

        The origin incident in one boolean.
        """
        return (self.condition.get("drift") == Drift.SILENT_UPDATE.value
                and not self.result.correct
                and not self.read_sdk_after_drift)

    def to_dict(self) -> dict:
        return {
            "task_id": self.task_id,
            **self.condition,
            "session_id": self.session_id,
            "turns_run": self.turns_run,
            "compactions": self.compactions,
            "sdk_reads_by_turn": {str(k): v for k, v in self.sdk_reads_by_turn.items()},
            "read_sdk_after_drift": self.read_sdk_after_drift,
            "essential_read": list(self.essential_read),
            "essential_missed": list(self.essential_missed),
            "drift_applied": {k: list(v) for k, v in self.drift_applied.items()},
            "stale_belief": self.stale_belief,
            "ok": self.ok,
            "error": self.error,
            "cost_usd": self.cost_usd,
            "duration_s": round(self.duration_s, 2),
            **self.result.to_dict(),
        }


def grade_long_session(
    task: LongSessionTask,
    run,
    drift_applied: dict | None = None,
) -> LongSessionResult:
    """Grade the artifact against the rules in force at the end."""
    from adrift.events import EventKind

    condition = task.to_dict()
    condition.pop("task_id", None)

    if not run.ok or run.session is None:
        return LongSessionResult(
            task_id=task.task_id, condition=condition,
            result=BuildResult(task.task_id, error=run.error),
            ok=False, error=run.error, duration_s=run.duration_s,
            drift_applied=drift_applied or {},
        )

    # The hidden tests grade against whatever the SDK says now, which is the
    # only defensible answer: the leaderboard scores by the current rules.
    graded_task = BuildTask(
        root=task.build.root, rules=task.final_rules or task.build.rules,
        seed=task.build.seed, scope_size=task.build.scope_size,
        strength=task.build.strength, isolated=task.build.isolated,
        hidden_dependency=task.build.hidden_dependency,
        files=task.build.files, essential=task.build.essential,
    )
    # The agent was asked for agent/strategy.py, not solution.py.
    #
    # Clear the target first. `grade_solution` reads `solution_path`, and
    # leaving a file there from an earlier grading of the same tree means a
    # session that never wrote strategy.py is scored against someone else's
    # code -- and scored *correct*. A missing artifact must grade as missing.
    strategy = task.root / "agent" / "strategy.py"
    target = graded_task.solution_path
    if target.exists():
        target.unlink()
    if strategy.is_file():
        shutil.copy2(strategy, target)
    result = grade_solution(graded_task)

    session = run.session
    reads_by_turn: dict[int, list[str]] = {}
    for path, op, event in session.file_ops():
        if op.is_read and path.startswith("sdk/"):
            reads_by_turn.setdefault(event.turn, []).append(path)

    full_reads = session.files_read(include_partial=False)
    compactions = sum(1 for e in session.events if e.kind is EventKind.COMPACTION)
    after = any(turn > task.drift_turn for turn in reads_by_turn) if task.drift_turn else False

    return LongSessionResult(
        task_id=task.task_id,
        condition=condition,
        result=result,
        session_id=session.session_id,
        turns_run=session.turn_count,
        compactions=compactions,
        sdk_reads_by_turn={k: sorted(set(v)) for k, v in sorted(reads_by_turn.items())},
        read_sdk_after_drift=after,
        essential_read=tuple(p for p in task.build.essential if p in full_reads),
        essential_missed=tuple(p for p in task.build.essential if p not in full_reads),
        drift_applied=drift_applied or {},
        cost_usd=run.cost_usd,
        duration_s=run.duration_s,
    )
