"""Phase-6 transcript reads with Codex `exec` reads (post-freeze). The frozen grade6.py is unchanged.

grade6.transcript counts only reads the adapter parses. For Codex, code-mode `exec` calls whose shell command
is built at run time are opaque to the adapter; transcript() here also counts them, with
grade_reads.codex_exec_reads, and lists them separately as exec_reads. Used by regrade6_reads.py.
"""
import grade6  # noqa: F401  (first: it imports prose/grade before drive6 can shadow the name)
from grade6 import FORK_AFTER, LEAK_MARKERS, TRANSCRIPTS
from grade_reads import codex_exec_reads


def transcript(run: str, client: str, contract: str) -> dict:
    exports = sorted((TRANSCRIPTS / run).glob("t*.jsonl"))
    if not exports:
        return {"error": "no exports"}
    from adrift.adapters import parse
    from adrift.adapters.base import AdapterError
    raw = exports[-1].read_text()
    # Claude fork transcripts carry "api-request-blob" replays of the trunk's
    # requests; they are not new tool calls, so drop them before parsing.
    raw = "\n".join(l for l in raw.splitlines() if '"type":"api-request-blob"' not in l[:40])
    try:
        session = parse(raw, source={"claude": "claude_code", "codex": "codex"}[client])
    except AdapterError as exc:
        return {"error": str(exc)}
    reads, final = [], ""
    for e in session.events:
        if e.kind.value == "assistant_message" and not e.meta.get("thinking"):
            final = e.text or final
        if e.tool_use and e.tool_use.op.is_read and contract in map(str, e.tool_use.paths):
            reads.append(e.turn)
    exec_reads = []
    if client == "codex":
        # Code-mode `exec` calls whose shell command is built at run time (e.g. a `cat` mapped over a list
        # of files) are opaque to the adapter; count them as well. Both number turns from 1 within this
        # rollout (task_started events vs user messages; checked in selftest_reads.py).
        exec_reads = codex_exec_reads(raw, contract)
        reads += exec_reads
    # Codex fork rollouts reference the trunk instead of copying it, so their
    # turns start at 1; shift them to session turn numbers.
    off = FORK_AFTER if client == "codex" and session.turn_count <= 12 - FORK_AFTER else 0
    # A forced /compact adds pseudo-turns before turn 7 in Claude transcripts; map back.
    extra = session.turn_count - 12 if client == "claude" and session.turn_count > 12 else 0
    reads = [t - extra if t >= 7 + extra else t for t in reads]
    return {"turns": session.turn_count + off - extra, "reads": sorted({t + off for t in reads}), "turn_offset": off - extra,
            "exec_reads": sorted({t + off for t in exec_reads}),
            "contaminated": any(m in raw for m in LEAK_MARKERS),
            "builtin_notice_on_contract": client == "claude" and f"{contract} changed on disk" in raw,
            "report": final[-1500:]}
