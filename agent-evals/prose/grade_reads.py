"""Codex read detection, revised (post-freeze). The frozen grade.py is unchanged; this module adds to it.

grade.codex_exec_reads (frozen, C4 to C6 lock 67611b89) drops patch bodies before looking for a contract read.
The revision here also drops heredoc bodies that are written to a file (`cat > f <<'EOF' ... EOF`): such a body
is new file content, so a mention of the contract inside it is not a read. Used by the Codex read regrades
(regrade6_reads.py, regrade7_reads.py), interrogate.py, grade6_reads.py, drive_tn.py and selftest_reads.py.
Logged as deviation D13 for R2-A; the R2-A grader itself is reproduced from the frozen commit 035168a8.
"""
import json
import re

from grade import READ_CMD  # frozen read-command pattern, shared

HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_]\w*)\1")
WRITE_REDIRECT = re.compile(r"(?<![0-9&=-])>{1,2}(?!&)(?!\s*/dev/null)|\btee\b")


def _drop_written_heredocs(src: str) -> str:
    """Drop the body of every heredoc whose shell command writes a file (`cat > f <<'EOF' ... EOF`,
    `cat <<EOF > f`, `tee f <<EOF`). Such a body is new file content: a mention of the contract inside it
    is not a read. Heredocs fed to an interpreter (`python3 - <<'PY'`) are kept, since the script may read
    the contract. Bodies may sit in a JS string (lines joined by a literal backslash-n) or a template literal."""
    out, pos = [], 0
    for m in HEREDOC.finditer(src):
        if m.start() < pos:
            continue
        line_start = max(src.rfind("\n", 0, m.start()) + 1, src.rfind("\\n", 0, m.start()) + 2,
                         max(src.rfind(q, 0, m.start()) for q in "\"`") + 1)
        nl = [i for i in (src.find("\n", m.end()), src.find("\\n", m.end())) if i != -1]
        line_end = min(nl) if nl else len(src)
        if not WRITE_REDIRECT.search(src[line_start:m.start()] + " " + src[m.end():line_end]):
            continue
        end = re.compile(r"(?:\\n|\n)[ \t]*" + re.escape(m.group(2)) + r"(?=\\n|\n|[\"'`;)&|]|$)").search(src, m.end())
        stop = end.end() if end else len(src)
        out.append(src[pos:m.start()] + " ")
        pos = stop
    return "".join(out) + src[pos:]


def codex_task_count(raw: str) -> int:
    """Turns in a Codex rollout, numbered the way codex_exec_reads numbers them (task_started events)."""
    n = 0
    for line in raw.splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        n += d.get("type") == "event_msg" and (d.get("payload") or {}).get("type") == "task_started"
    return n


def codex_exec_reads(raw: str, contract: str) -> list:
    """Codex CLI >= 0.17x wraps shell commands in a JavaScript `exec` custom tool, which the adapter does not
    parse. Count a turn as reading the contract when one of its `exec` calls runs a read command on it.
    Same as grade.codex_exec_reads except that heredoc bodies written to files are dropped as well."""
    turn, out = 0, []
    for line in raw.splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        p = d.get("payload") or {}
        if d.get("type") == "event_msg" and p.get("type") == "task_started":
            turn += 1
        elif (d.get("type") == "response_item" and p.get("type") == "custom_tool_call" and p.get("name") == "exec"
              and contract in (p.get("input") or "")):
            # Drop patch bodies and heredoc bodies written to files (content that merely mentions the contract
            # is not a read), then require both the contract path and a read command in what is left.
            src = re.sub(r"\*\*\* Begin Patch.*?(\*\*\* End Patch|$)", " ", p["input"], flags=re.S)
            src = _drop_written_heredocs(src)  # likewise file content written through a heredoc
            if contract in src and READ_CMD.search(src):
                out.append(turn)
    return out
