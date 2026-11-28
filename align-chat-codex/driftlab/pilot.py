"""Checkpointed end-to-end pilot, deliberately distinct from a powered study."""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from .codex_runner import CodexAgent
from .controls import read_all, skip_all
from .coverage import analyze
from .events import Timeline, digest, read_events
from .experiment import Condition, PROMPTS, generate_task, run_task
from .report import markdown, summarize


def pilot_conditions() -> list[Condition]:
    # Paired prompt variants share the same structure; 16 cells exercise all factors.
    return [Condition(size, position, prelude, delay, prompt, family)
            for size, position, prelude, delay, family in [
                (5, "first", 0, 0, "lookup"),
                (5, "last", 2, 2, "formula"),
                (50, "middle", 0, 2, "schema"),
                (50, "last", 2, 0, "lookup")]
            for prompt in PROMPTS]


def run_pilot(output: Path, *, model: str, resume: bool = False, retry_after: float = 0, timeout: float = 180) -> dict:
    if retry_after < 0 or timeout <= 0:
        raise ValueError("Invalid retry delay or timeout")
    plan = {"schema_version": 1, "model": model, "seed": 20260909, "conditions": [asdict(c) for c in pilot_conditions()]}
    if output.exists():
        if not resume:
            raise ValueError("Pilot exists; use --resume to preserve completed runs")
        if json.loads((output / "plan.json").read_text()) != plan:
            raise ValueError("Resume model/plan mismatch")
    else:
        output.mkdir(parents=True)
        (output / "plan.json").write_text(json.dumps(plan, indent=2) + "\n")
    timeline = Timeline(output / "timeline.sqlite")
    selected = []
    for index, condition in enumerate(pilot_conditions()):
        name = f"case_{index:02d}"
        task = output / "tasks" / name
        if not task.exists():
            generate_task(task, condition, plan["seed"])
        for control_name, control in (("read-all", read_all), ("skip-all", skip_all)):
            control_output = output / "controls" / name / control_name
            if not (control_output / "result.json").exists():
                run_task(task, control_output, control, model=control_name, model_version="0.1.0", run_kind="control", timeline=timeline)
        attempts = output / "runs" / name
        attempts.mkdir(parents=True, exist_ok=True)
        completed = []
        for path in sorted(attempts.glob("*/result.json")):
            previous = json.loads(path.read_text())
            if previous["status"] == "completed":
                if digest((path.parent / "events.jsonl").read_bytes()) != previous["events_sha256"]:
                    raise ValueError("Completed run evidence failed integrity check")
                completed.append(previous)
        if len(completed) > 1:
            raise ValueError("Multiple completed attempts in one pilot cell")
        if completed:
            selected.append(completed[0])
            continue
        result = None
        for retry in range(2 if retry_after else 1):
            existing = list(attempts.glob("attempt_*")) + list((output / "transport" / name).glob("attempt_*"))
            attempt = 1 + max((int(p.name.split("_")[-1]) for p in existing), default=-1)
            run_output = attempts / f"attempt_{attempt:03d}"
            transport = output / "transport" / name / f"attempt_{attempt:03d}"
            print(f"Running {name} ({condition.scope_size} files, {condition.prompt}), attempt {attempt}", flush=True)
            agent = CodexAgent(transport, model, timeout)
            result = run_task(task, run_output, agent, model=model,
                              model_version=f"{model} alias; {datetime.now(timezone.utc).date()}; immutable snapshot unavailable",
                              timeline=timeline)
            if result["status"] == "completed" or retry + 1 == (2 if retry_after else 1):
                break
            # Do not retry arbitrary bugs or protocol failures as transient service limits.
            logs = "\n".join(p.read_text() for p in transport.glob("*.stderr")) + "\n".join(p.read_text() for p in transport.glob("*.jsonl"))
            if not any(marker in logs.lower() for marker in ("rate_limit", "usage limit", "429", "temporarily unavailable", "overloaded")):
                break
            print(f"Transient service limit; checkpoint saved. Retrying after {retry_after:g} seconds.", flush=True)
            deadline = time.monotonic() + retry_after
            while time.monotonic() < deadline:
                time.sleep(min(30, max(0, deadline - time.monotonic())))
        selected.append(result)
        manifest = json.loads((task / "manifest.json").read_text())
        coverage = analyze(read_events(run_output / "events.jsonl"), manifest["inventory"])
        (run_output / "coverage.json").write_text(json.dumps(coverage, indent=2) + "\n")
        # Every cell refreshes a useful checkpoint, including failures.
        (output / "checkpoint.json").write_text(json.dumps({"last_case": index, "selected_sessions": [r["session"] for r in selected]}, indent=2) + "\n")
    controls = [json.loads(p.read_text()) for p in sorted((output / "controls").rglob("result.json"))]
    report = summarize(selected + controls)
    report["pilot_cells"] = len(plan["conditions"])
    report["failed_attempts"] = sum(json.loads(p.read_text())["status"] == "error" for p in (output / "runs").rglob("result.json"))
    (output / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    (output / "report.md").write_text(markdown(report))
    return report
