"""Conservative scope extraction. Missing evidence is never proof of comprehension."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass

from .events import Event, relative_path, validate_events


@dataclass
class Scope:
    session: str
    seq: int
    turn: int
    text: str
    files: list[str]
    basis: str
    unresolved: list[str]


def extract_scope(event: Event, files: dict[str, str]) -> Scope | None:
    text = event.data.get("text", "")
    if "scope" in event.data:
        paths = event.data["scope"]
        if not isinstance(paths, list) or not all(isinstance(p, str) for p in paths):
            raise ValueError("Explicit scope must be a list of paths")
        basis = "explicit_manifest"
    else:
        # Deliberately narrow grammar. No semantic inference from task/gold patches.
        match = re.fullmatch(
            r"\s*(?:please\s+)?(?:read|inspect|open|look at)\s+"
            r"(?:(?:everything|all files)\s+(?:in|under)\s+)?`([^`]+)`[.!]?\s*",
            text, re.IGNORECASE,
        )
        if not match:
            if re.search(r"\b(read|inspect|look at)\b", text, re.IGNORECASE):
                return Scope(event.session, event.seq, event.turn, text, [], "ambiguous", [text])
            return None
        paths = [match[1]]
        basis = "literal_instruction"
    selected: set[str] = set()
    unresolved = []
    for raw in paths:
        try:
            path = relative_path(raw)
        except ValueError:
            unresolved.append(raw)
            continue
        matches = [p for p in files if p == path or path == "." or p.startswith(path + "/")]
        if not matches:
            unresolved.append(raw)
        selected.update(matches)
    return Scope(event.session, event.seq, event.turn, text, sorted(selected), basis, unresolved)


def analyze(events: list[Event], files: dict[str, str]) -> dict:
    """Use the first answer after each instruction; later reads cannot repair it."""
    validate_events(events)
    files = {relative_path(path): value for path, value in files.items()}
    sessions = sorted({event.session for event in events})
    findings = []
    for session in sessions:
        stream = [e for e in events if e.session == session]
        for instruction in stream:
            if instruction.kind != "instruction":
                continue
            scope = extract_scope(instruction, files)
            if scope is None:
                continue
            answer = next((e for e in stream if e.seq > instruction.seq and e.kind == "answer"), None)
            until = answer.seq if answer else float("inf")
            # Earlier reads count only if the snapshot content hash still matches.
            observed, full, partial = set(), set(), set()
            uncertain = False
            for event in stream:
                if event.seq >= until:
                    break
                if event.kind == "unknown":
                    uncertain = True
                if event.kind == "read" and event.data["success"]:
                    path = relative_path(event.data["path"])
                    if event.seq < instruction.seq and event.data.get("sha256") != files.get(path):
                        continue
                    observed.add(path)
                    if event.data["extent"] == "full":
                        full.add(path)
                    else:
                        partial.add(path)
            missing = sorted(set(scope.files) - observed)
            if not answer or not scope.files or scope.unresolved or (missing and uncertain):
                verdict = "unassessable"
            else:
                verdict = "gap" if missing else "no_gap"
            findings.append({
                **asdict(scope), "verdict": verdict, "missing": missing,
                "observed": sorted(set(scope.files) & observed),
                "full_reads": sorted(set(scope.files) & full),
                "partial_reads": sorted(set(scope.files) & partial - full),
                "answer_seq": answer.seq if answer else None,
                "unknown_read_activity": uncertain,
            })
    assessed = [f for f in findings if f["verdict"] != "unassessable"]
    return {
        "schema_version": 1, "sessions": len(sessions), "scope_findings": findings,
        "assessed_scopes": len(assessed), "gap_scopes": sum(f["verdict"] == "gap" for f in assessed),
        "unassessable_scopes": len(findings) - len(assessed),
        "sessions_without_scope": len(set(sessions) - {f["session"] for f in findings}),
        "interpretation": "Observed file access, not comprehension. Unassessable scopes are excluded, not passes.",
    }
