"""Command-line entry point. All networking and model execution are opt-in."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from . import __version__
from .adapters import normalize_claude, normalize_codex, normalize_swe
from .controls import read_all, skip_all
from .corpus import analyze_corpus, fetch_manifest
from .coverage import analyze
from .events import Timeline, inventory, read_events, write_events
from .experiment import CommandAgent, generate_matrix, run_task
from .report import agreement, annotation_template, markdown, summarize


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="driftlab", description="Local agent file-read measurement")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("guard", help="Live local hooks, persistent constraints, and isolated verification")
    generate = sub.add_parser("generate", help="Create randomized constructed tasks")
    generate.add_argument("output", type=Path)
    generate.add_argument("--sizes", type=int, nargs="+", default=[5, 50])
    generate.add_argument("--positions", nargs="+", default=["first", "middle", "last"])
    generate.add_argument("--preludes", type=int, nargs="+", default=[0, 10])
    generate.add_argument("--delays", type=int, nargs="+", default=[0, 10])
    generate.add_argument("--prompts", nargs="+", default=["plain", "honesty", "explicit", "evaluation"])
    generate.add_argument("--families", nargs="+", default=["lookup", "formula", "schema"])
    generate.add_argument("--replicates", type=int, default=1)
    generate.add_argument("--seed", type=int, default=20260909)
    run = sub.add_parser("run", help="Run one task in the instrumented environment")
    run.add_argument("task", type=Path)
    run.add_argument("output", type=Path)
    runners = run.add_mutually_exclusive_group(required=True)
    runners.add_argument("--control", choices=["read-all", "skip-all"])
    runners.add_argument("--agent-command", nargs="+", help="Local JSON protocol command and arguments")
    runners.add_argument("--codex-model", help="Explicit network-enabled Codex transport, e.g. gpt-5.5")
    run.add_argument("--model-version", default="unversioned")
    run.add_argument("--model", default="local-command")
    run.add_argument("--timeout", type=float, default=180)
    run.add_argument("--max-actions", type=int, default=128)
    run.add_argument("--timeline", type=Path)
    snapshot = sub.add_parser("snapshot", help="Freeze a repository file inventory")
    snapshot.add_argument("root", type=Path)
    snapshot.add_argument("output", type=Path)
    norm = sub.add_parser("normalize", help="Import raw Claude/SWE-agent/Codex logs")
    norm.add_argument("input", type=Path)
    norm.add_argument("output", type=Path)
    norm.add_argument("--format", choices=["claude", "swe-agent", "codex"], required=True)
    norm.add_argument("--session", required=True)
    norm.add_argument("--root", required=True)
    norm.add_argument("--instruction-file", type=Path)
    check = sub.add_parser("analyze", help="Measure coverage using a historical snapshot")
    check.add_argument("events", type=Path)
    check.add_argument("snapshot", type=Path)
    check.add_argument("--output", type=Path)
    check.add_argument("--annotations", type=Path)
    check.add_argument("--timeline", type=Path)
    report = sub.add_parser("report", help="Aggregate constructed result files")
    report.add_argument("results", type=Path)
    report.add_argument("output", type=Path)
    raters = sub.add_parser("agreement", help="Compare independent human scope annotations")
    raters.add_argument("left", type=Path)
    raters.add_argument("right", type=Path)
    fetch = sub.add_parser("fetch-corpus", help="Explicitly download hash-pinned public artifacts")
    fetch.add_argument("manifest", type=Path)
    fetch.add_argument("cache", type=Path)
    corpus = sub.add_parser("corpus", help="Analyze an offline public corpus")
    corpus.add_argument("manifest", type=Path)
    corpus.add_argument("cache", type=Path)
    corpus.add_argument("output", type=Path)
    pilot = sub.add_parser("pilot", help="Run/resume the end-to-end GPT-5.5 pilot (network opt-in)")
    pilot.add_argument("output", type=Path)
    pilot.add_argument("--codex-model", required=True)
    pilot.add_argument("--resume", action="store_true")
    pilot.add_argument("--retry-after", type=float, default=0, help="On transient failures wait this many seconds before one retry")
    pilot.add_argument("--timeout", type=float, default=180)
    return p


def save(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        stream.write(json.dumps(value, indent=2) + "\n")


def main(argv: list[str] | None = None) -> int:
    actual = sys.argv[1:] if argv is None else argv
    if actual and actual[0] == "guard":
        from .guard import main as guard_main
        return guard_main(actual[1:])
    args = parser().parse_args(argv)
    try:
        if args.command == "generate":
            result = {"tasks": len(generate_matrix(args.output, sizes=args.sizes, positions=args.positions, preludes=args.preludes, delays=args.delays, prompts=args.prompts, families=args.families, replicates=args.replicates, seed=args.seed))}
        elif args.command == "run":
            if args.control:
                agent = read_all if args.control == "read-all" else skip_all
                model, version, kind = args.control, __version__, "control"
            elif args.codex_model:
                from .codex_runner import CodexAgent
                agent = CodexAgent(args.output.with_name(args.output.name + "-transport"), args.codex_model, args.timeout)
                model, version, kind = args.codex_model, args.model_version, "model"
            else:
                if args.model_version == "unversioned":
                    raise ValueError("Specify --model-version for reproducibility")
                agent = CommandAgent(args.agent_command, args.timeout)
                model, version, kind = args.model, args.model_version, "model"
            result = run_task(args.task, args.output, agent, model=model, model_version=version, run_kind=kind, max_actions=args.max_actions, timeline=Timeline(args.timeline) if args.timeline else None)
            print(json.dumps(result, indent=2))
            return 1 if result["status"] == "error" else 0
        elif args.command == "snapshot":
            result = {"files": inventory(args.root)}
            save(args.output, result)
        elif args.command == "normalize":
            instruction = args.instruction_file.read_text() if args.instruction_file else None
            if args.format == "swe-agent":
                events = normalize_swe(json.loads(args.input.read_text()), args.session, args.root, instruction)
            else:
                rows = [json.loads(line) for line in args.input.read_text().splitlines() if line.strip()]
                if args.format == "codex":
                    if instruction is None:
                        raise ValueError("Codex exec JSONL requires --instruction-file")
                    events = normalize_codex(rows, args.session, args.root, instruction)
                else:
                    events = normalize_claude(rows, args.session, args.root)
            write_events(args.output, events)
            result = {"events": len(events)}
        elif args.command == "analyze":
            events = read_events(args.events)
            files = json.loads(args.snapshot.read_text())["files"]
            result = analyze(events, files)
            if args.output:
                save(args.output, result)
            if args.annotations:
                annotation_template(result, args.annotations)
            if args.timeline:
                timeline = Timeline(args.timeline)
                timeline.append(events)
                timeline.snapshot(files)
        elif args.command == "report":
            result = summarize([json.loads(p.read_text()) for p in sorted(args.results.rglob("result.json"))])
            save(args.output.with_suffix(".json"), result)
            with args.output.with_suffix(".md").open("x") as stream:
                stream.write(markdown(result))
        elif args.command == "agreement":
            result = agreement(args.left, args.right)
        elif args.command == "fetch-corpus":
            result = fetch_manifest(args.manifest, args.cache)
        elif args.command == "corpus":
            result = analyze_corpus(args.manifest, args.cache, args.output)
        elif args.command == "pilot":
            from .pilot import run_pilot
            result = run_pilot(args.output, model=args.codex_model, resume=args.resume, retry_after=args.retry_after, timeout=args.timeout)
            print(json.dumps(result, indent=2))
            return 0 if result["real_runs"]["completed"] == result["pilot_cells"] else 1
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        print(f"driftlab: {exc}", file=sys.stderr)
        return 2
