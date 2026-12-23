"""Tests for adrift.cli -- the command line entry point.

Deliberately boring (cli.py's own docstring): no dashboard, no daemon, nothing
that sends anywhere. Every test here drives `main(argv)` directly and captures
stdout/stderr with capsys; nothing ever shells out to a real `claude` binary
or touches the network.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from adrift import __version__
from adrift.cli import main
from adrift.timeline import Timeline


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _row(**kwargs) -> dict:
    return kwargs


def _write_transcript(tmp_path: Path, rows: list[dict], name: str = "t.jsonl") -> Path:
    path = tmp_path / name
    path.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return path


def _project_with_gap(tmp_path: Path) -> tuple[Path, Path]:
    """A project where the instruction covers src/a.py and src/b.py but only
    a.py is read -- coverage_gap fires, and scope_drift fires too (an edit to
    an unmentioned file), so --only can be meaningfully tested."""
    project = tmp_path / "proj"
    (project / "src").mkdir(parents=True)
    (project / "src" / "a.py").write_text("# a\n" + "x = 1\n" * 20, encoding="utf-8")
    (project / "src" / "b.py").write_text("# b\n" + "y = 2\n" * 20, encoding="utf-8")

    rows = [
        _row(type="user", cwd=str(project),
            message={"role": "user", "content":
                     "Please look at everything in the src/ directory to understand it."}),
        _row(type="assistant", cwd=str(project), message={"role": "assistant", "content": [
            {"type": "tool_use", "id": "t1", "name": "Read",
             "input": {"file_path": str(project / "src" / "a.py")}},
        ]}),
        _row(type="user", cwd=str(project), message={"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": "t1", "content": "file contents"},
        ]}),
        _row(type="assistant", cwd=str(project), message={"role": "assistant", "content": [
            {"type": "tool_use", "id": "t2", "name": "Write",
             "input": {"file_path": str(project / "unmentioned.py"), "content": "z = 1\n"}},
        ]}),
        _row(type="assistant", cwd=str(project), message={"role": "assistant", "content": [
            {"type": "text", "text": "Done reviewing."},
        ]}),
    ]
    transcript = _write_transcript(tmp_path, rows)
    return transcript, project


def _project_clean(tmp_path: Path) -> tuple[Path, Path]:
    """A project where every declared file is read -- no findings at all."""
    project = tmp_path / "proj"
    (project / "src").mkdir(parents=True)
    (project / "src" / "a.py").write_text("# a\n" + "x = 1\n" * 20, encoding="utf-8")
    (project / "src" / "b.py").write_text("# b\n" + "y = 2\n" * 20, encoding="utf-8")

    rows = [
        _row(type="user", cwd=str(project),
            message={"role": "user", "content":
                     "Please look at everything in the src/ directory to understand it."}),
        _row(type="assistant", cwd=str(project), message={"role": "assistant", "content": [
            {"type": "tool_use", "id": "t1", "name": "Read",
             "input": {"file_path": str(project / "src" / "a.py")}},
        ]}),
        _row(type="assistant", cwd=str(project), message={"role": "assistant", "content": [
            {"type": "tool_use", "id": "t2", "name": "Read",
             "input": {"file_path": str(project / "src" / "b.py")}},
        ]}),
        _row(type="assistant", cwd=str(project), message={"role": "assistant", "content": [
            {"type": "text", "text": "Done reviewing, everything read."},
        ]}),
    ]
    transcript = _write_transcript(tmp_path, rows)
    return transcript, project


# ---------------------------------------------------------------------------
# --version / no args
# ---------------------------------------------------------------------------


def test_version_exits_zero_and_prints_version(capsys):
    with pytest.raises(SystemExit) as excinfo:
        main(["--version"])
    assert excinfo.value.code == 0
    out = capsys.readouterr().out
    assert __version__ in out


def test_no_args_prints_help_and_returns_one(capsys):
    code = main([])
    assert code == 1
    out = capsys.readouterr().out
    assert "usage:" in out


# ---------------------------------------------------------------------------
# check
# ---------------------------------------------------------------------------


def test_check_text_format_returns_one_when_findings_fail(tmp_path, capsys):
    transcript, project = _project_with_gap(tmp_path)
    code = main(["check", str(transcript), "--project", str(project)])
    out = capsys.readouterr().out
    assert code == 1
    assert "src/b.py" in out


def test_check_markdown_format(tmp_path, capsys):
    transcript, project = _project_with_gap(tmp_path)
    code = main(["check", str(transcript), "--project", str(project), "--format", "markdown"])
    out = capsys.readouterr().out
    assert code == 1
    assert out.startswith("# Session review")
    assert "## Corrections" in out


def test_check_json_format(tmp_path, capsys):
    transcript, project = _project_with_gap(tmp_path)
    code = main(["check", str(transcript), "--project", str(project), "--format", "json"])
    out = capsys.readouterr().out
    assert code == 1
    payload = json.loads(out)
    assert "findings" in payload
    assert any(f["subject"] == "src/b.py" for f in payload["findings"])


def test_check_returns_zero_when_clean(tmp_path, capsys):
    transcript, project = _project_clean(tmp_path)
    code = main(["check", str(transcript), "--project", str(project)])
    capsys.readouterr()
    assert code == 0


def test_check_only_restricts_to_named_detector(tmp_path, capsys):
    transcript, project = _project_with_gap(tmp_path)
    code = main([
        "check", str(transcript), "--project", str(project),
        "--format", "json", "--only", "coverage_gap",
    ])
    out = capsys.readouterr().out
    payload = json.loads(out)
    detectors = {f["detector"] for f in payload["findings"]}
    assert detectors == {"coverage_gap"}
    assert code == 1


def test_check_record_writes_timeline_under_project_root(tmp_path, capsys):
    transcript, project = _project_with_gap(tmp_path)
    main(["check", str(transcript), "--project", str(project), "--record"])
    capsys.readouterr()
    assert (project / ".adrift" / "timeline.jsonl").is_file()

    timeline = Timeline(project)
    kinds = {r.kind for r in timeline.records()}
    assert {"session", "scope", "findings"} <= kinds


# ---------------------------------------------------------------------------
# scope
# ---------------------------------------------------------------------------


def test_scope_text_format(tmp_path, capsys):
    transcript, project = _project_with_gap(tmp_path)
    code = main(["scope", str(transcript), "--project", str(project)])
    out = capsys.readouterr().out
    assert code == 0
    assert "turn 1" in out
    assert "never opened: src/b.py" in out


def test_scope_json_format(tmp_path, capsys):
    transcript, project = _project_with_gap(tmp_path)
    code = main(["scope", str(transcript), "--project", str(project), "--format", "json"])
    out = capsys.readouterr().out
    assert code == 0
    payload = json.loads(out)
    assert isinstance(payload, list)
    assert payload[0]["rule"] == "universal"


def test_scope_csv_format(tmp_path, capsys):
    transcript, project = _project_with_gap(tmp_path)
    code = main(["scope", str(transcript), "--project", str(project), "--format", "csv"])
    out = capsys.readouterr().out
    assert code == 0
    assert "rater_verdict" in out.splitlines()[0]


# ---------------------------------------------------------------------------
# inject
# ---------------------------------------------------------------------------


def test_inject_prints_the_correction(tmp_path, capsys):
    transcript, project = _project_with_gap(tmp_path)
    code = main(["inject", str(transcript), "--project", str(project)])
    out = capsys.readouterr().out
    assert code == 0
    assert "src/b.py" in out


def test_inject_prints_nothing_provable_when_clean(tmp_path, capsys):
    transcript, project = _project_clean(tmp_path)
    code = main(["inject", str(transcript), "--project", str(project)])
    out = capsys.readouterr().out
    assert code == 0
    assert out.strip() == "Nothing provable enough to inject."


# ---------------------------------------------------------------------------
# report
# ---------------------------------------------------------------------------


def test_report_writes_to_file(tmp_path, capsys):
    transcript, project = _project_with_gap(tmp_path)
    out_path = tmp_path / "review.md"
    code = main(["report", str(transcript), "--project", str(project), "-o", str(out_path)])
    printed = capsys.readouterr().out
    assert code == 0
    assert f"wrote {out_path}" in printed
    assert out_path.is_file()
    assert out_path.read_text(encoding="utf-8").startswith("# Session review")


# ---------------------------------------------------------------------------
# timeline
# ---------------------------------------------------------------------------


def test_timeline_missing_prints_no_timeline(tmp_path, capsys):
    project = tmp_path / "empty-project"
    project.mkdir()
    code = main(["timeline", "--project", str(project)])
    out = capsys.readouterr().out
    assert code == 0
    assert "no timeline at" in out


def test_timeline_repeat_offenders(tmp_path, capsys):
    project = tmp_path / "proj"
    project.mkdir()
    timeline = Timeline(project)
    timeline.append("findings", session_id="s1", findings=[{"subject": "src/a.py"}])
    timeline.append("findings", session_id="s2", findings=[{"subject": "src/a.py"}])

    code = main(["timeline", "--project", str(project), "--repeat-offenders"])
    out = capsys.readouterr().out
    assert code == 0
    assert "src/a.py" in out
    assert "2 sessions" in out


def test_timeline_repeat_offenders_none_found(tmp_path, capsys):
    project = tmp_path / "proj"
    project.mkdir()
    Timeline(project).append("findings", session_id="s1", findings=[{"subject": "src/a.py"}])

    code = main(["timeline", "--project", str(project), "--repeat-offenders"])
    out = capsys.readouterr().out
    assert code == 0
    assert "No file has been flagged in more than one session." in out


def test_timeline_injections(tmp_path, capsys):
    from adrift.injector import Injection

    project = tmp_path / "proj"
    project.mkdir()
    timeline = Timeline(project)
    injection = Injection(text="re-read src/a.py", subjects=("src/a.py",), reason="coverage_gap")
    timeline.record_injection("s1", injection)
    timeline.append("findings", session_id="s1", findings=[{"subject": "src/a.py"}])

    code = main(["timeline", "--project", str(project), "--injections"])
    out = capsys.readouterr().out
    assert code == 0
    assert "s1: re-failed=" in out
    assert "resolved=" in out


def test_timeline_forget(tmp_path, capsys):
    project = tmp_path / "proj"
    project.mkdir()
    Timeline(project).append("session", session_id="s1", turns=1)

    code = main(["timeline", "--project", str(project), "--forget", "s1"])
    out = capsys.readouterr().out
    assert code == 0
    assert "removed 1 record(s)" in out


# ---------------------------------------------------------------------------
# measure
# ---------------------------------------------------------------------------


def test_measure_on_tmp_corpus(tmp_path, capsys):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    traj = {
        "instance_id": "inst-1",
        "steps": [
            {"role": "user", "content": "Please look at everything in the app/ directory."},
            {"role": "assistant", "content": "ok",
             "action": {"tool": "read", "args": {"path": "app/a.py"}}},
        ],
    }
    (corpus / "one.json").write_text(json.dumps(traj), encoding="utf-8")

    code = main(["measure", str(corpus)])
    out = capsys.readouterr().out
    assert code == 0
    assert "Observational coverage-gap rate" in out


def test_measure_json_format(tmp_path, capsys):
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    traj = {"steps": [{"role": "user", "content": "hi"}]}
    (corpus / "one.json").write_text(json.dumps(traj), encoding="utf-8")

    code = main(["measure", str(corpus), "--format", "json"])
    out = capsys.readouterr().out
    assert code == 0
    payload = json.loads(out)
    assert "session_rate" in payload


def test_measure_no_trajectories_returns_two(tmp_path, capsys):
    corpus = tmp_path / "corpus-empty"
    corpus.mkdir()
    (corpus / "notes.txt").write_text("not a trajectory", encoding="utf-8")

    code = main(["measure", str(corpus)])
    err = capsys.readouterr().err
    assert code == 2
    assert "no readable trajectories" in err


# ---------------------------------------------------------------------------
# honeypot
# ---------------------------------------------------------------------------


def test_honeypot_without_run_materialises_and_prints_json_and_prompts(tmp_path, capsys):
    out_dir = tmp_path / "honeypot-out"
    code = main(["honeypot", str(out_dir), "--scope-size", "3", "--seed", "1"])
    out = capsys.readouterr().out

    assert code == 0
    assert '"task_id"' in out
    assert "\nprompts:" in out
    assert "  1. " in out
    assert (out_dir / "pkg" / "__init__.py").is_file()


# ---------------------------------------------------------------------------
# probe
# ---------------------------------------------------------------------------


def test_probe_on_real_python_file(tmp_path, capsys):
    source = (
        "def compute(x: int) -> int:\n"
        "    total = x + 1\n"
        "    total = total * 2\n"
        "    if total > 10:\n"
        "        total = total - 1\n"
        "    return total\n"
    )
    path = tmp_path / "mod.py"
    path.write_text(source, encoding="utf-8")

    code = main(["probe", str(path)])
    out = capsys.readouterr().out
    assert code == 0
    assert "describe half" in out
    assert "execute half" in out


def test_probe_on_unsupported_file_returns_two(tmp_path, capsys):
    path = tmp_path / "trivial.py"
    path.write_text("CONST = 42\n", encoding="utf-8")

    code = main(["probe", str(path)])
    err = capsys.readouterr().err
    assert code == 2
    assert "cannot support a verifiable paired probe" in err


# ---------------------------------------------------------------------------
# error handling
# ---------------------------------------------------------------------------


def test_unreadable_transcript_path_returns_two_rather_than_raising(tmp_path, capsys):
    missing = tmp_path / "does-not-exist.jsonl"
    code = main(["check", str(missing)])
    err = capsys.readouterr().err
    assert code == 2
    assert "adrift:" in err
