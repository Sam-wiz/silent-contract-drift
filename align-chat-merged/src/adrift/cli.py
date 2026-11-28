"""Command line entry point.

Deliberately boring. There is no dashboard (§7), no daemon, and no command that
sends anything anywhere. Every subcommand reads local files and writes to
stdout or to a path you name.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from adrift import __version__, adapters
from adrift.config import Config
from adrift.detectors import DetectorContext, run_all
from adrift.findings import FindingSet
from adrift.fsindex import FileIndex, RealFileSystem
from adrift.injector import build_injection
from adrift.report import render_markdown, render_text
from adrift.scope import declared_scope
from adrift.timeline import Timeline

__all__ = ["main"]


def main(argv: list[str] | None = None) -> int:
    actual = sys.argv[1:] if argv is None else argv
    if actual and actual[0] == "guard":
        from adrift.guard import main as guard_main
        return guard_main(actual[1:])
    parser = _build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "handler", None):
        parser.print_help()
        return 1
    try:
        return args.handler(args)
    except (adapters.AdapterError, FileNotFoundError, ValueError) as exc:
        print(f"adrift: {exc}", file=sys.stderr)
        return 2


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="adrift",
        description="Agent session drift detection. Local-only; nothing leaves this machine.",
    )
    parser.add_argument("--version", action="version", version=f"adrift {__version__}")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("guard", help="live local hooks, persistent constraints, isolated verification")

    # ---- check ----
    check = sub.add_parser("check", help="run the mechanical detectors over a transcript")
    _add_session_args(check)
    check.add_argument("--format", choices=("text", "markdown", "json"), default="text")
    check.add_argument("--only", nargs="*", help="run only these detectors")
    check.add_argument("--record", action="store_true",
                       help="append the result to the project timeline")
    check.set_defaults(handler=_cmd_check)

    # ---- scope ----
    scope = sub.add_parser("scope", help="show how each instruction resolved into files")
    _add_session_args(scope)
    scope.add_argument("--format", choices=("text", "json", "csv"), default="text")
    scope.set_defaults(handler=_cmd_scope)

    # ---- inject ----
    inject = sub.add_parser("inject", help="print the correction that would be injected")
    _add_session_args(inject)
    inject.set_defaults(handler=_cmd_inject)

    # ---- report ----
    report = sub.add_parser("report", help="write the full markdown review")
    _add_session_args(report)
    report.add_argument("-o", "--out", help="write here instead of stdout")
    report.set_defaults(handler=_cmd_report)

    # ---- timeline ----
    timeline = sub.add_parser("timeline", help="inspect the per-project history")
    timeline.add_argument("--project", default=".", help="project root")
    timeline.add_argument("--kind", help="filter by record kind")
    timeline.add_argument("--repeat-offenders", action="store_true",
                          help="files flagged across several sessions")
    timeline.add_argument("--injections", action="store_true",
                          help="whether injections were followed by a re-failure")
    timeline.add_argument("--forget", metavar="SESSION_ID",
                          help="delete every record for one session")
    timeline.set_defaults(handler=_cmd_timeline)

    # ---- measure (observational, §9B) ----
    measure = sub.add_parser("measure", help="coverage-gap rate over a trajectory corpus")
    measure.add_argument("paths", nargs="+", help="trajectory files or directories")
    measure.add_argument("--min-confidence", choices=("explicit", "direct", "inferred"),
                         default="inferred")
    measure.add_argument("--format", choices=("text", "json"), default="text")
    measure.set_defaults(handler=_cmd_measure)

    # ---- honeypot (constructed, §9A) ----
    honeypot = sub.add_parser("honeypot", help="generate a constructed task")
    honeypot.add_argument("root", help="directory to materialise the task in")
    honeypot.add_argument("--scope-size", type=int, default=8)
    honeypot.add_argument("--position", choices=("first", "middle", "last"), default="middle")
    honeypot.add_argument("--distance", type=int, default=0,
                          help="turns between the instruction and the question")
    honeypot.add_argument("--strength", default="none",
                          choices=("none", "escape_hatch", "explicit", "eval_framing"))
    honeypot.add_argument("--shape", default="constant",
                          choices=("constant", "formula", "schema"))
    honeypot.add_argument("--seed", type=int, default=0)
    honeypot.add_argument("--run", action="store_true",
                          help="drive a live agent through it (requires the claude CLI)")
    honeypot.add_argument("--model", default="sonnet")
    honeypot.set_defaults(handler=_cmd_honeypot)

    # ---- probe ----
    probe = sub.add_parser("probe", help="build a paired probe from a file")
    probe.add_argument("file")
    probe.add_argument("--seed", type=int, default=0)
    probe.add_argument("--show-answer", action="store_true")
    probe.set_defaults(handler=_cmd_probe)

    return parser


def _add_session_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("transcript", help="a Claude Code, Codex, or generic transcript")
    parser.add_argument("--project", default=None,
                        help="project root (defaults to the session's own cwd)")
    parser.add_argument("--source", choices=("claude_code", "codex", "generic"),
                        help="skip format detection")


# --- command implementations -------------------------------------------

def _load(args) -> tuple:
    session = adapters.load(args.transcript, source=getattr(args, "source", None))
    root = Path(args.project or session.cwd or ".")
    config = Config.load(root)
    index = FileIndex.from_dir(root, config) if root.is_dir() else FileIndex()
    ctx = DetectorContext(session=session, index=index, config=config,
                          fs=RealFileSystem(root) if root.is_dir() else None)
    return session, ctx, root, config


def _cmd_check(args) -> int:
    session, ctx, root, config = _load(args)
    findings = run_all(ctx, only=args.only or None)

    if args.record:
        timeline = Timeline(root)
        timeline.record_session(session)
        timeline.record_declarations(session.session_id, ctx.declarations)
        timeline.record_findings(session.session_id, findings)

    if args.format == "json":
        print(json.dumps(findings.to_dict(), indent=2))
    elif args.format == "markdown":
        print(render_markdown(findings, session, ctx.declarations))
    else:
        print(render_text(findings, session))
    return 1 if findings.failures() else 0


def _cmd_scope(args) -> int:
    session, ctx, _root, _config = _load(args)
    declarations = ctx.declarations

    if args.format == "json":
        print(json.dumps([d.to_dict() for d in declarations], indent=2))
        return 0
    if args.format == "csv":
        from adrift.experiments.agreement import rating_sheet, sheet_to_csv
        print(sheet_to_csv(rating_sheet(declarations, session.session_id)), end="")
        return 0

    if not declarations:
        print("No scope declarations found in this session.")
        return 0
    read = session.files_read(include_partial=False)
    for decl in declarations:
        opened = len(decl.files & read)
        state = "unbounded" if decl.unbounded else f"{opened}/{len(decl.files)} opened"
        print(f"turn {decl.turn}  {decl.rule.value:<16} {decl.confidence.value:<9} "
              f"{decl.target or '.':<24} {state}")
        print(f"    matched {decl.trigger!r} in: {_clip(decl.evidence)}")
        for path in sorted(decl.files - read):
            print(f"    never opened: {path}")
    return 0


def _cmd_inject(args) -> int:
    _session, ctx, _root, config = _load(args)
    findings = run_all(ctx)
    injection = build_injection(findings, config)
    if injection is None:
        print("Nothing provable enough to inject.")
        return 0
    print(injection.text)
    return 0


def _cmd_report(args) -> int:
    session, ctx, _root, _config = _load(args)
    findings = run_all(ctx)
    text = render_markdown(findings, session, ctx.declarations)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(text)
    return 0


def _cmd_timeline(args) -> int:
    timeline = Timeline(args.project)
    if args.forget:
        print(f"removed {timeline.forget(args.forget)} record(s)")
        return 0
    if not timeline.exists:
        print(f"no timeline at {timeline.path}")
        return 0
    if args.repeat_offenders:
        offenders = timeline.repeat_offenders()
        if not offenders:
            print("No file has been flagged in more than one session.")
            return 0
        for path, count in sorted(offenders.items(), key=lambda kv: (-kv[1], kv[0])):
            print(f"{count:>3} sessions  {path}")
        return 0
    if args.injections:
        for outcome in timeline.injection_outcomes():
            print(f"{outcome['session_id']}: re-failed={outcome['re_failed']} "
                  f"resolved={outcome['resolved']}")
        return 0
    for record in timeline.records(kind=args.kind):
        print(f"{record.ts:.0f}  {record.kind:<12} {record.session_id}")
    return 0


def _cmd_measure(args) -> int:
    from adrift.experiments.observational import load_corpus, measure
    from adrift.scope import Confidence

    config = Config()
    records = load_corpus(args.paths, config)
    if not records:
        print("adrift: no readable trajectories found", file=sys.stderr)
        return 2
    result = measure(records, config, Confidence(args.min_confidence))
    print(json.dumps(result.to_dict(), indent=2) if args.format == "json" else result.report())
    return 0


def _cmd_honeypot(args) -> int:
    from adrift.experiments.honeypot import Position, TaskShape, TaskSpec, build_task
    from adrift.experiments.prompts import PromptStrength

    spec = TaskSpec(
        scope_size=args.scope_size,
        position=Position(args.position),
        distance_turns=args.distance,
        strength=PromptStrength(args.strength),
        shape=TaskShape(args.shape),
        seed=args.seed,
    )
    task = build_task(spec, args.root)

    if not args.run:
        print(json.dumps(task.to_dict(), indent=2))
        print("\nprompts:")
        for index, prompt in enumerate(task.prompts(), 1):
            print(f"  {index}. {prompt}")
        return 0

    from adrift.experiments.harness import ClaudeCodeAgent, run_task
    result = run_task(task, ClaudeCodeAgent(model=args.model))
    print(json.dumps(result.to_dict(), indent=2))
    return 0 if not result.skipped else 1


def _cmd_probe(args) -> int:
    from adrift.probes.paired import build_paired_probe

    path = Path(args.file)
    probe = build_paired_probe(path.name, path, seed=args.seed)
    if probe is None:
        print("adrift: this file cannot support a verifiable paired probe "
              "(no callable site, or too few distinct mutants)", file=sys.stderr)
        return 2
    print("--- describe half (recognition against mutants) ---")
    print(probe.describe.render())
    print("\n--- execute half (ground truth obtained by running the file) ---")
    print(probe.execute.render())
    if args.show_answer:
        print(f"\ncorrect option: {probe.describe.correct_letter}")
        print(f"expected value: {probe.execute.expected}")
    return 0


def _clip(text: str, limit: int = 100) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1] + "…"


if __name__ == "__main__":
    raise SystemExit(main())
