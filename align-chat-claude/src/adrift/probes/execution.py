"""Running real code to get real ground truth.

The rule from Project Context.md §3 is absolute: **no ground truth on disk, no
probe.** Every reference architecture in that section constructs its task
*around* ground truth it already holds; we would be inferring the task from
intent we do not have. The way out is to only ever build a probe whose answer
we obtained by executing the actual file.

So this module runs code. It runs it in a subprocess, with a timeout, isolated
from the ambient environment, in the directory the probe belongs to -- and if
anything at all goes wrong it returns a failure rather than a value. A probe
built on a guess is worse than no probe.
"""

from __future__ import annotations

import ast
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

__all__ = ["CallSite", "ExecutionOutcome", "PythonRunner", "callable_sites"]


@dataclass(frozen=True)
class ExecutionOutcome:
    ok: bool
    value: str = ""
    error: str = ""

    def __bool__(self) -> bool:
        return self.ok


@dataclass(frozen=True)
class CallSite:
    """A function we can call with concrete arguments to get a concrete value."""

    name: str
    args: tuple[object, ...]
    lineno: int

    @property
    def expression(self) -> str:
        return f"{self.name}({', '.join(repr(a) for a in self.args)})"


class PythonRunner:
    """Executes one call against one file, in a subprocess."""

    def __init__(self, timeout: float = 10.0, python: str | None = None):
        self.timeout = timeout
        self.python = python or sys.executable

    def call(self, file_path: str | Path, site: CallSite, cwd: str | Path | None = None) -> ExecutionOutcome:
        target = Path(file_path)
        script = _HARNESS.format(
            path=repr(str(target.resolve())),
            name=repr(site.name),
            args=repr(list(site.args)),
        )
        return self.run_script(script, cwd=cwd or target.parent)

    def run_script(self, script: str, cwd: str | Path | None = None) -> ExecutionOutcome:
        try:
            completed = subprocess.run(
                [self.python, "-I", "-c", script],
                capture_output=True, text=True, timeout=self.timeout,
                cwd=str(cwd) if cwd else None,
            )
        except subprocess.TimeoutExpired:
            return ExecutionOutcome(False, error="timeout")
        except (OSError, ValueError) as exc:
            return ExecutionOutcome(False, error=f"{type(exc).__name__}: {exc}")
        if completed.returncode != 0:
            return ExecutionOutcome(False, error=(completed.stderr or "").strip()[-400:])
        value = (completed.stdout or "").strip()
        if not value:
            return ExecutionOutcome(False, error="no output")
        return ExecutionOutcome(True, value=value)


_HARNESS = """
import importlib.util, sys
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('_adrift_probe_target', {path})
module = importlib.util.module_from_spec(spec)
sys.modules['_adrift_probe_target'] = module
spec.loader.exec_module(module)
fn = getattr(module, {name})
print(repr(fn(*{args})))
"""


# --- picking something worth calling ------------------------------------

#: Deterministic arguments by annotation, then by parameter name. Fixed values,
#: never random: a probe has to be reproducible from its seed and its file.
_BY_ANNOTATION = {
    "int": 12, "float": 2.5, "str": "probe", "bool": True,
    "list": [1, 2, 3], "tuple": (1, 2), "dict": {"k": 1}, "set": {1, 2},
}

_BY_NAME_HINT = (
    (("count", "size", "length", "num", "n", "index", "base", "score", "total",
      "amount", "level", "depth", "limit", "width", "height", "age"), 12),
    (("name", "text", "label", "key", "path", "word", "message", "title"), "probe"),
    (("items", "values", "rows", "entries", "data", "seq", "numbers"), [1, 2, 3]),
    (("flag", "enabled", "verbose", "strict", "debug"), True),
    (("rate", "ratio", "factor", "weight", "pct", "percent"), 2.5),
)


def callable_sites(source: str, max_args: int = 3) -> list[CallSite]:
    """Every module-level function we can invoke with fixed arguments.

    Skips private functions, entry points, generators, decorated functions and
    anything taking *args/**kwargs -- not because they cannot be called, but
    because the value they return is less likely to be a stable, checkable
    thing, and an unstable expected value is an unverifiable probe.
    """
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return []

    out: list[CallSite] = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if isinstance(node, ast.AsyncFunctionDef):
            continue
        if node.name.startswith("_") or node.name in {"main", "run", "cli"}:
            continue
        if node.decorator_list:
            continue
        if node.args.vararg or node.args.kwarg or node.args.posonlyargs:
            continue
        if any(isinstance(n, (ast.Yield, ast.YieldFrom)) for n in ast.walk(node)):
            continue

        required = node.args.args[: len(node.args.args) - len(node.args.defaults)]
        if len(required) > max_args:
            continue
        args = tuple(_argument_for(a) for a in required)
        if any(a is _UNKNOWN for a in args):
            continue
        out.append(CallSite(name=node.name, args=args, lineno=node.lineno))
    return out


class _Unknown:
    def __repr__(self):
        return "<unknown>"


_UNKNOWN = _Unknown()


def _argument_for(arg: ast.arg):
    annotation = _annotation_name(arg.annotation)
    if annotation and annotation in _BY_ANNOTATION:
        return _BY_ANNOTATION[annotation]
    if annotation and annotation not in _BY_ANNOTATION:
        return _UNKNOWN   # a custom type; we cannot fabricate one honestly
    lowered = arg.arg.lower()
    for hints, value in _BY_NAME_HINT:
        if lowered in hints:
            return value
    for hints, value in _BY_NAME_HINT:
        if any(hint in lowered for hint in hints):
            return value
    return 12   # unannotated and unhinted: an int is the safest default


def _annotation_name(node) -> str | None:
    if node is None:
        return None
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Subscript):
        return _annotation_name(node.value)
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return "unsupported"
