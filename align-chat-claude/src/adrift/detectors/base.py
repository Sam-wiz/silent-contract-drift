"""Detector contract and registry.

A detector reads a `DetectorContext` and returns findings. It may look at the
session, the file index, and the filesystem. It may not call a model -- that is
Layer 2's job, held back deliberately (§6.3), and mixing the two would give the
mechanical layer the false-positive surface it exists to avoid.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Protocol, Sequence, runtime_checkable

from adrift.config import Config
from adrift.events import Session
from adrift.findings import Finding, FindingSet
from adrift.fsindex import FileIndex, FileSystem
from adrift.events import FileOp
from adrift.paths import is_glob
from adrift.scope import ScopeDeclaration, declared_scope


@dataclass
class DetectorContext:
    session: Session
    index: FileIndex
    config: Config = field(default_factory=Config)
    fs: FileSystem | None = None
    _declarations: tuple[ScopeDeclaration, ...] | None = None

    @property
    def declarations(self) -> tuple[ScopeDeclaration, ...]:
        """Scope declarations, computed once and shared by every detector."""
        if self._declarations is None:
            self._declarations = tuple(
                declared_scope(self.session, self.index, self.config)
            )
        return self._declarations

    def files_read(self, include_partial: bool = True) -> frozenset[str]:
        """Every file the session acquired knowledge of.

        Three things beyond a literal `Read`, each of which the detector was
        wrong about at some point:

        * **Glob reads.** A shell sweep -- `for f in sdk/*.py; do cat "$f";
          done`, or `find src -name '*.py' | xargs cat` -- records one path
          containing metacharacters, not one path per file. Only the index can
          turn that back into files, which is why this lives here and not on
          `Session`.

        * **Search results.** A `Grep` over a directory names no file in its
          arguments, but its *output* names every file that matched, and the
          agent saw lines from each. Those count as partial reads. Without this
          the detector accuses anyone who navigates by search -- and Next
          Analysis §3 makes the same point about index-backed tools: an index
          query is a legitimate way to acquire knowledge without a read event.

        * **Unknown tools that return paths.** An MCP code-index server is
          `FileOp.NONE` to us. If its result names indexed files, the agent saw
          them. Treated as partial, never as a full read.
        """
        out: set[str] = set()
        for path in self.session.files_read(include_partial=include_partial):
            if is_glob(path):
                out.update(self.index.match(path))
            else:
                out.add(path)
        if include_partial:
            out.update(self.search_results())
        return frozenset(out)

    def search_results(self) -> frozenset[str]:
        """Indexed files named in the output of a search or index tool."""
        out: set[str] = set()
        for use_event, result_event in tool_pairs(self.session).values():
            use = use_event.tool_use
            if use is None or result_event is None:
                continue
            if use.op not in (FileOp.SEARCH, FileOp.NONE):
                continue
            if use.name not in ("search", "other"):
                continue
            text = (result_event.tool_result.text
                    if result_event.tool_result else result_event.text)
            out.update(_paths_in(text or "", self.index))
        return frozenset(out)

    def with_declarations(self, declarations: Sequence[ScopeDeclaration]) -> "DetectorContext":
        return DetectorContext(
            session=self.session, index=self.index, config=self.config,
            fs=self.fs, _declarations=tuple(declarations),
        )


@runtime_checkable
class Detector(Protocol):
    name: str

    def run(self, ctx: DetectorContext) -> list[Finding]: ...


def tool_pairs(session: Session) -> dict[str, tuple]:
    """Link each tool call to its result by call id.

    Detectors that reason about *outcomes* -- did the tests fail? -- need the
    result attached to the call that produced it, and the schema keeps them as
    separate events on purpose so that a transcript with missing results still
    parses.
    """
    from adrift.events import EventKind

    uses: dict[str, object] = {}
    results: dict[str, object] = {}
    for event in session.events:
        if event.kind is EventKind.TOOL_USE and event.tool_use and event.tool_use.call_id:
            uses.setdefault(event.tool_use.call_id, event)
        elif event.kind is EventKind.TOOL_RESULT and event.tool_result and event.tool_result.call_id:
            results.setdefault(event.tool_result.call_id, event)
    return {cid: (use, results.get(cid)) for cid, use in uses.items()}


#: Anything path-shaped, resolved against the index so that arbitrary prose in
#: a tool result cannot invent coverage.
_PATH_TOKEN = re.compile(r"(?:[\w.@+-]+/)*[\w.@+-]+\.[A-Za-z0-9]{1,8}")


def _paths_in(text: str, index: FileIndex) -> set[str]:
    if not text:
        return set()
    out: set[str] = set()
    for match in _PATH_TOKEN.finditer(text):
        token = match.group(0).lstrip("./")
        if token in index:
            out.add(token)
    return out
