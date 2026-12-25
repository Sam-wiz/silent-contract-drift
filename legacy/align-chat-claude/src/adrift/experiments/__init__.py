"""The experiment that decides whether the product is worth building.

Project Context.md §9: "Do not build the product yet. Get the number first."
Everything in `adrift.detectors` exists because this package can show the
phenomenon is real; if it cannot, §9's decision rule says stop.

Two arms, per §9:

* **constructed** (`honeypot`, `harness`, `prompts`) -- ground truth by
  construction, so there is no arguing about what "scope" meant
* **observational** (`observational`) -- the in-the-wild rate over public
  trajectories

Plus the pieces that make either publishable: `stats` (intervals and the
committed decision rule), `agreement` (inter-rater agreement on the
enumeration rule), and `replay` (the counterfactual).
"""

from adrift.experiments import agreement, harness, honeypot, observational, prompts, replay, stats
from adrift.experiments.harness import (
    AgentRun,
    ClaudeCodeAgent,
    HoneypotRun,
    ScriptedSessionAgent,
    grade_run,
    run_task,
    summarise,
)
from adrift.experiments.honeypot import HoneypotTask, Position, TaskShape, TaskSpec, build_task, conditions
from adrift.experiments.observational import ObservationalResult, load_corpus, measure
from adrift.experiments.prompts import LADDER, PromptStrength, render
from adrift.experiments.stats import Decision, Rate, decide, wilson_interval

__all__ = [
    "AgentRun", "ClaudeCodeAgent", "Decision", "HoneypotRun", "HoneypotTask",
    "LADDER", "ObservationalResult", "Position", "PromptStrength", "Rate",
    "ScriptedSessionAgent", "TaskShape", "TaskSpec", "agreement", "build_task",
    "conditions", "decide", "grade_run", "harness", "honeypot", "load_corpus",
    "measure", "observational", "prompts", "render", "replay", "run_task",
    "stats", "summarise", "wilson_interval",
]
