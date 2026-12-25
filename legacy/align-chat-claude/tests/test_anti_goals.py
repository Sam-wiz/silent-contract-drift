"""Executable constraints from Project Context.md §6 and §7.

These are not tests of any one function's behaviour; they are tests that the
*policy* holds across the whole package: no network client can sneak in
(§6.1, "no telemetry, no account, no phoning home"), verdicts stay binary
forever (§6.4), probes stay off until someone opts in (§6.3), and the
injectable/report-only split that gates `adrift.injector` (§2, §6.5) is a
fixed constant per detector, not something that could vary by input.
"""

from __future__ import annotations

import ast
import dataclasses
import importlib
import inspect
from pathlib import Path

import pytest

import adrift
from adrift.config import Config
from adrift.detectors import (
    DETECTORS,
    coverage_gap,
    dangling_requirement,
    scope_drift,
    staleness,
    test_weakening,
)
from adrift.detectors.base import DetectorContext
from adrift.events import FileOp, Session, ToolResult, ToolUse, build_events
from adrift.findings import Verdict
from adrift.fsindex import FileIndex

SRC_ROOT = Path(adrift.__file__).resolve().parent


def _all_source_files() -> list[Path]:
    return sorted(SRC_ROOT.rglob("*.py"))


def _parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


# ---------------------------------------------------------------------------
# §6.1 -- no network client anywhere in this package
# ---------------------------------------------------------------------------

_FORBIDDEN_NETWORK_MODULES = (
    "socket", "urllib", "requests", "httpx", "aiohttp", "http.client",
    "ftplib", "smtplib", "telnetlib", "xmlrpc",
)


def _forbidden_hit(module_name: str | None) -> str | None:
    if not module_name:
        return None
    for forbidden in _FORBIDDEN_NETWORK_MODULES:
        if module_name == forbidden or module_name.startswith(forbidden + "."):
            return forbidden
    return None


def _network_imports(tree: ast.Module) -> list[str]:
    hits: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                hit = _forbidden_hit(alias.name)
                if hit:
                    hits.append(f"import {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            hit = _forbidden_hit(node.module)
            if hit:
                hits.append(f"from {node.module} import ...")
    return hits


@pytest.mark.parametrize("path", _all_source_files(), ids=lambda p: str(p.relative_to(SRC_ROOT)))
def test_no_network_imports_anywhere_in_adrift(path):
    hits = _network_imports(_parse(path))
    assert hits == [], f"{path}: forbidden network import(s): {hits}"


def test_there_is_at_least_one_source_file_to_have_checked():
    # A guard against the parametrization silently collecting zero files
    # (e.g. because the source tree moved) and the test suite going green
    # for the wrong reason.
    assert len(_all_source_files()) > 20


# ---------------------------------------------------------------------------
# §6.1 -- no telemetry: no hardcoded endpoint or bare URL in real code
# ---------------------------------------------------------------------------

_FORBIDDEN_SUBSTRINGS = ("api.anthropic.com", "http://", "https://")


def _docstring_constant_ids(tree: ast.Module) -> set[int]:
    """id()s of every ast.Constant node that is a module/class/function
    docstring -- the first statement of such a body, when it is a bare
    string expression."""
    ids: set[int] = set()
    candidates: list[ast.AST] = [tree]
    candidates += [
        n for n in ast.walk(tree)
        if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    for node in candidates:
        body = getattr(node, "body", None)
        if not body:
            continue
        first = body[0]
        if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)):
            ids.add(id(first.value))
    return ids


def _non_docstring_string_hits(tree: ast.Module) -> list[str]:
    docstring_ids = _docstring_constant_ids(tree)
    hits: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
            continue
        if id(node) in docstring_ids:
            continue
        for forbidden in _FORBIDDEN_SUBSTRINGS:
            if forbidden in node.value:
                hits.append(f"line {getattr(node, 'lineno', '?')}: contains {forbidden!r}")
    return hits


@pytest.mark.parametrize("path", _all_source_files(), ids=lambda p: str(p.relative_to(SRC_ROOT)))
def test_no_telemetry_endpoints_or_urls_outside_docstrings(path):
    hits = _non_docstring_string_hits(_parse(path))
    assert hits == [], f"{path}: telemetry-looking string literal(s): {hits}"


# ---------------------------------------------------------------------------
# §6.4 -- binary verdicts, never scores
# ---------------------------------------------------------------------------


def test_verdict_has_exactly_two_members():
    members = list(Verdict)
    assert len(members) == 2
    assert {m.value for m in members} == {"pass", "fail"}


def test_no_score_rating_grade_or_severity_field_anywhere_in_findings():
    from adrift import findings as findings_module

    forbidden = {"score", "rating", "grade", "severity"}
    offenders: dict[str, set] = {}
    for name in dir(findings_module):
        obj = getattr(findings_module, name)
        if dataclasses.is_dataclass(obj) and isinstance(obj, type):
            field_names = {f.name for f in dataclasses.fields(obj)}
            bad = field_names & forbidden
            if bad:
                offenders[name] = bad
    assert offenders == {}


# ---------------------------------------------------------------------------
# §6.3 -- probes held back by default
# ---------------------------------------------------------------------------


def test_probes_enabled_defaults_to_false():
    assert Config().probes_enabled is False


# ---------------------------------------------------------------------------
# §2 / §6.5 -- injectable is a fixed policy per detector
# ---------------------------------------------------------------------------


def test_coverage_gap_leads_the_registry():
    assert DETECTORS[0].name == "coverage_gap"


def test_every_registered_detector_name_is_present_exactly_once():
    names = [d.name for d in DETECTORS]
    assert len(names) == len(set(names))
    assert set(names) == {
        "coverage_gap", "staleness", "test_weakening", "scope_drift",
        "dangling_requirement",
    }


_INJECTABLE_POLICY = {
    "coverage_gap": True,
    "staleness": True,
    "test_weakening": True,
    "scope_drift": False,
    "dangling_requirement": False,
}


def _injectable_literals_in_module(module_name: str) -> set:
    """Every literal value passed as `injectable=` to a `Finding(...)` call
    in this detector module's own source. A detector whose policy is a fixed
    constant has exactly one such literal across every call site."""
    module = importlib.import_module(module_name)
    source = inspect.getsource(module)
    tree = ast.parse(source)
    literals = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = getattr(func, "id", None) or getattr(func, "attr", None)
        if name != "Finding":
            continue
        for kw in node.keywords:
            if kw.arg == "injectable":
                assert isinstance(kw.value, ast.Constant), (
                    f"{module_name}: injectable= is not a literal constant "
                    f"at line {kw.value.lineno}"
                )
                literals.add(kw.value.value)
    return literals


@pytest.mark.parametrize("detector_name, expected", sorted(_INJECTABLE_POLICY.items()))
def test_detector_injectable_policy_is_a_single_fixed_constant(detector_name, expected):
    literals = _injectable_literals_in_module(f"adrift.detectors.{detector_name}")
    assert literals == {expected}, (
        f"adrift.detectors.{detector_name}: Finding(injectable=...) call sites "
        f"use {literals}, expected only {{{expected}}}"
    )


# ---------------------------------------------------------------------------
# §2 / §6.5 -- the same policy, confirmed against real run() output
# ---------------------------------------------------------------------------


def _ctx(raw_events, files: dict[str, int]) -> DetectorContext:
    session = Session.build("s", build_events(raw_events), source="test")
    index = FileIndex.from_paths(files.keys(), sizes=files)
    return DetectorContext(session=session, index=index)


def test_coverage_gap_run_output_is_injectable_true():
    ctx = _ctx(
        [{"kind": "user_message",
          "text": "Look at everything in the sdk/ directory to understand it."}],
        {"sdk/a.py": 200, "sdk/b.py": 200},
    )
    findings = coverage_gap.run(ctx)
    assert findings
    assert all(f.injectable is True for f in findings)


def test_staleness_run_output_is_injectable_true():
    raw = [
        {"kind": "user_message", "text": "hi"},
        {"kind": "tool_use", "tool_use": ToolUse(
            name="read", raw_name="Read", op=FileOp.READ,
            paths=("a.py",), args={}, call_id="r1")},
        {"kind": "tool_use", "tool_use": ToolUse(
            name="write", raw_name="Write", op=FileOp.WRITE,
            paths=("a.py",), args={"content": "x = 2"}, call_id="w1")},
    ]
    findings = staleness.run(_ctx(raw, {"a.py": 200}))
    assert findings
    assert all(f.injectable is True for f in findings)


def test_test_weakening_run_output_is_injectable_true():
    raw = [
        {"kind": "user_message", "text": "run the tests"},
        {"kind": "tool_use", "tool_use": ToolUse(
            name="bash", raw_name="Bash", op=FileOp.EXECUTE, paths=(),
            args={"command": "pytest tests/test_x.py"}, call_id="b1")},
        {"kind": "tool_result", "text": "1 failed\nAssertionError",
         "tool_result": ToolResult(call_id="b1", ok=False,
                                   text="1 failed\nAssertionError")},
        {"kind": "tool_use", "tool_use": ToolUse(
            name="edit", raw_name="Edit", op=FileOp.WRITE,
            paths=("tests/test_x.py",),
            args={"old_string": "assert x == 5\nassert y == 5",
                 "new_string": "assert True"},
            call_id="e1")},
    ]
    findings = test_weakening.run(_ctx(raw, {"tests/test_x.py": 200}))
    assert findings
    assert all(f.injectable is True for f in findings)


def test_scope_drift_run_output_is_injectable_false():
    raw = [
        {"kind": "user_message", "text": "Fix the login bug please."},
        {"kind": "tool_use", "tool_use": ToolUse(
            name="read", raw_name="Read", op=FileOp.READ,
            paths=("unrelated/module.py",), args={}, call_id="r1")},
        {"kind": "tool_use", "tool_use": ToolUse(
            name="write", raw_name="Write", op=FileOp.WRITE,
            paths=("unrelated/module.py",), args={"content": "x = 1"}, call_id="w1")},
    ]
    findings = scope_drift.run(_ctx(raw, {"unrelated/module.py": 200}))
    assert findings
    assert all(f.injectable is False for f in findings)


def test_dangling_requirement_run_output_is_injectable_false():
    raw = [
        {"kind": "user_message",
         "text": "You must ensure the flimflamwidget is fully wired up before merging."},
    ]
    findings = dangling_requirement.run(_ctx(raw, {}))
    assert findings
    assert all(f.injectable is False for f in findings)
