"""Codex code-mode read detection with heredoc stripping (moved out of grade.py on 27 Dec 2026).

grade.py is hashed by the C5, C6, A and R2 freezes, so it stays byte-identical to the locked version.
This module holds the later Phase 6 / Phase 7 parser (commit 7c178397): codex_exec_reads here also drops
heredoc bodies that a shell command writes to a file (a mention of the contract there is not a read), and
codex_task_count numbers turns the same way. Phase 6/7 regrades, interrogate.py, grade6.py and
selftest_reads.py import from here. R2-A and C4-C6 never call these functions.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from grade import READ_CMD  # noqa: E402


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
    parse. Count a turn as reading the contract when one of its `exec` calls runs a read command on it."""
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
