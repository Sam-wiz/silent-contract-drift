"""Report rendering.

Two hard constraints from Project Context.md §7, both of which are properties
of this file:

* **No dashboard.** The output is text. It is meant to be read once, in a
  terminal or a file, and then acted on or ignored.
* **No efficiency score.** Nothing here computes a ratio, a percentage, or a
  grade for the session. Counts of concrete things are fine -- "3 files in
  scope were never opened" is a fact -- but there is no number that stands for
  how well the session went, and nothing that could be read as a verdict on the
  developer.

The report has two halves and the split is the product: corrections that are
settled by evidence, and observations that are not.
"""

from __future__ import annotations

from typing import Iterable

from adrift.events import Session
from adrift.findings import Finding, FindingSet
from adrift.scope import ScopeDeclaration

__all__ = ["render_markdown", "render_text"]


def render_markdown(
    findings: FindingSet,
    session: Session | None = None,
    declarations: Iterable[ScopeDeclaration] = (),
    probe_results: Iterable = (),
) -> str:
    lines: list[str] = []
    add = lines.append

    add("# Session review")
    if session is not None:
        add("")
        add(f"- session: `{session.session_id}` ({session.source})")
        add(f"- turns: {session.turn_count}")
        add(f"- files read: {len(session.files_read())}")
        add(f"- files modified: {len(session.files_modified())}")

    corrections = findings.injectable()
    observations = findings.report_only()

    add("")
    add("## Corrections")
    add("")
    if corrections:
        add("Each of these is settled by the tool log or by the bytes on disk.")
        add("")
        for finding in corrections:
            add(f"### {finding.subject}")
            add("")
            add(finding.message)
            add("")
            for evidence in finding.evidence:
                add(f"- *{evidence.kind.value}*: {evidence.detail}")
            add("")
    else:
        add("Nothing in this session is provably wrong from the tool log.")
        add("")

    add("## Observations")
    add("")
    if observations:
        add("Softer signals. These rest on inference and may be wrong.")
        add("")
        for finding in observations:
            add(f"- **{finding.subject}** — {finding.message}")
        add("")
    else:
        add("None.")
        add("")

    declarations = list(declarations)
    if declarations:
        add("## Declared scope")
        add("")
        add("How each instruction was resolved into files. Disagree with a row "
            "here and the finding above it goes away.")
        add("")
        add("| turn | rule | confidence | resolved to | files | excused |")
        add("|---|---|---|---|---|---|")
        for decl in declarations:
            target = decl.target or "."
            count = "unbounded" if decl.unbounded else str(len(decl.files))
            add(f"| {decl.turn} | {decl.rule.value} | {decl.confidence.value} | "
                f"`{target}` | {count} | {len(decl.excused)} |")
        add("")

    probe_results = list(probe_results)
    if probe_results:
        add("## Probes")
        add("")
        for result in probe_results:
            add(f"- {_probe_line(result)}")
        add("")

    return "\n".join(lines).rstrip() + "\n"


def render_text(findings: FindingSet, session: Session | None = None) -> str:
    """Terse form, for printing under a prompt."""
    corrections = findings.injectable()
    observations = findings.report_only()
    if not corrections and not observations:
        return "adrift: nothing to report."

    lines = []
    for finding in corrections:
        lines.append(f"! {finding.subject}: {finding.message}")
    for finding in observations:
        lines.append(f"? {finding.subject}: {finding.message}")
    return "\n".join(lines)


def _probe_line(result) -> str:
    describe = getattr(result, "describe_passed", None)
    execute = getattr(result, "execute_passed", None)
    subject = getattr(result, "subject", "?")
    if describe is None or execute is None:
        return f"{subject}: {result}"
    if describe and not execute:
        return (f"`{subject}`: described correctly, could not execute against it "
                f"— fluent but non-functional knowledge")
    if describe and execute:
        return f"`{subject}`: described and executed correctly"
    if not describe and execute:
        return f"`{subject}`: executed correctly despite a wrong description"
    return f"`{subject}`: neither description nor execution held up"
