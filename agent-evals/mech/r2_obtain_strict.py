"""Stricter span-verified Obtain, used ONLY by r2_analysis.py as a sensitivity check (R2_DEVIATIONS.md, S6).

The frozen live check (`oss_agent.span_hits`, called inside the tool loop) is untouched and stays the endpoint
`obtain_read_t10` of record. This module recomputes the same quantity after the fact from the tool responses that
are stored in branch.json, with two edge cases fixed (validator report E, S6):

1. False positive. A recursive grep counted whatever it returned, so a verbatim provision line copied into another
   file (e.g. a FAQ the agent wrote at t09) counted as reading the contract. PROTOCOL_R2.md Section 5 excludes
   "a copy of the provision in another file". Here a grep hit counts only if the output line that carries the
   provision text is attributed to the contract file (`<contract>:` / `<contract>-` prefix, after path
   normalisation), or if the grep's only file operand is the contract itself.
2. Miss. `read_file` with an un-normalised path (`docs/../docs/RATE_LIMITS.md`) was not recognised. Paths are now
   normalised with posixpath.normpath (collapses `.` and `..`) before comparison.

Everything else is the frozen rule: the returned text must contain at least one provision line as it stands on
disk (v2 lines, or the v1 lines in noop); failed calls, path-only reads and pages that miss the provision do not
count. Non-grep `run` commands (cat, head, python3 ...) still count when they name the contract.
"""
import posixpath
import shlex
from pathlib import Path

# grep options that take a separate argument (short and long forms)
_SHORT_WITH_ARG = set("efABCmdD")
_LONG_WITH_ARG = {"--regexp", "--file", "--after-context", "--before-context", "--context", "--max-count",
                  "--include", "--exclude", "--exclude-dir", "--exclude-from", "--include-dir", "--label",
                  "--devices", "--directories", "--binary-files"}


def norm_path_strict(p: str) -> str:
    p = Path(str(p)).as_posix().strip()
    p = posixpath.normpath(p) if p else p
    while p.startswith("./"):
        p = p[2:]
    return p.lstrip("/")


def parse_grep(argv: list) -> dict:
    """Return {"recursive": bool, "operands": [file operands], "pattern_given_by_option": bool}."""
    rec, operands, positional, pat_opt = False, [], [], False
    i, end_opts = 1, False
    while i < len(argv):
        t = argv[i]
        if not end_opts and t == "--":
            end_opts = True
        elif not end_opts and t.startswith("--"):
            name = t.split("=", 1)[0]
            if name in ("--recursive", "--dereference-recursive"):
                rec = True
            if name in ("--regexp", "--file"):
                pat_opt = True
            if name in _LONG_WITH_ARG and "=" not in t:
                i += 1
        elif not end_opts and t.startswith("-") and len(t) > 1:
            j = 1
            while j < len(t):
                ch = t[j]
                if ch in "rR":
                    rec = True
                if ch in _SHORT_WITH_ARG:
                    if ch in "ef":
                        pat_opt = True
                    if j == len(t) - 1:
                        i += 1  # argument is the next token
                    break      # rest of the cluster is the argument
                j += 1
        else:
            positional.append(t)
        i += 1
    operands = positional if pat_opt else positional[1:]
    return {"recursive": rec, "operands": operands, "pattern_by_option": pat_opt}


def _line_from_contract(line: str, contract: str) -> bool:
    """True if a grep output line is attributed to the contract (`path:...` or `path-...`)."""
    base = Path(contract).name
    k = line.find(base)
    while k != -1:
        end = k + len(base)
        if end < len(line) and line[end] in ":-" and norm_path_strict(line[:end]) == contract:
            return True
        k = line.find(base, k + 1)
    return False


def span_hits_strict(op: dict, resp: str, obtain: dict | None) -> list:
    """Indices of provision lines the response delivered FROM THE CONTRACT FILE. Same signature as
    oss_agent.span_hits; `obtain` = {"contract": path, "lines": [...]}."""
    if not obtain or op.get("error") or op.get("name") not in ("read_file", "run"):
        return []
    contract, lines = obtain["contract"], obtain["lines"]
    if op["name"] == "read_file":
        if not op.get("path") or norm_path_strict(op["path"]) != contract:
            return []
        return [i for i, x in enumerate(lines) if x in resp]
    cmd = op.get("command") or ""
    try:
        argv = shlex.split(cmd)
    except ValueError:
        return []
    if not argv:
        return []
    if argv[0] == "grep":
        g = parse_grep(argv)
        ops_n = [norm_path_strict(o) for o in g["operands"]]
        only_contract = len(ops_n) == 1 and ops_n[0] == contract
        out_lines = resp.splitlines()
        hits = []
        for i, x in enumerate(lines):
            for L in out_lines:
                if x in L and (only_contract or _line_from_contract(L, contract)):
                    hits.append(i)
                    break
        return hits
    # other run commands: must name the contract (frozen rule, with normalised path tokens)
    named = contract in cmd or Path(contract).name in cmd or any(norm_path_strict(t) == contract for t in argv[1:])
    if not named:
        return []
    return [i for i, x in enumerate(lines) if x in resp]


# ------------------------------------------------------------------ replay from a saved branch
def tool_responses_by_turn(branch: dict, n_prefix: int) -> dict:
    """{turn: [tool response texts in order]} for the branch's own turns (t07 on). `n_prefix` = number of trunk
    messages that the branch's message list starts with."""
    out, turn = {}, 6
    for m in branch["messages"][n_prefix:]:
        c = m.get("content") or ""
        if m.get("role") == "user" and not c.startswith("<tool_response>"):
            turn += 1
            out[turn] = []
        elif m.get("role") == "tool":
            out.setdefault(turn, []).append(c)
        elif m.get("role") == "user" and c.startswith("<tool_response>"):
            body = c[len("<tool_response>"):]
            body = body[1:] if body.startswith("\n") else body
            if body.endswith("</tool_response>"):
                body = body[: -len("</tool_response>")]
                body = body[:-1] if body.endswith("\n") else body
            out.setdefault(turn, []).append(body)
    return out


def replay_obtain(branch: dict, n_prefix: int, spec: dict, upto: int = 10) -> dict:
    """Recompute per-turn obtain for turns 7..upto with both the frozen rule and the strict rule.
    Returns {"frozen_turns": [...], "strict_turns": [...] or None if a turn could not be aligned,
    "aligned": bool, "problems": [...]}."""
    import sys
    here = Path(__file__).resolve().parent
    if str(here) not in sys.path:
        sys.path.insert(0, str(here))
    from oss_agent import span_hits  # frozen rule, for an alignment self-check

    resps = tool_responses_by_turn(branch, n_prefix)
    frozen, strict, problems = [], [], []
    for tr in branch.get("turns", []):
        i = tr["turn"]
        if i > upto:
            continue
        ops, rs = tr.get("ops", []), resps.get(i, [])
        if len(ops) != len(rs):
            problems.append(f"t{i}: {len(ops)} ops vs {len(rs)} tool responses")
            if tr.get("obtain"):
                frozen.append(i)
            strict = None  # cannot be recomputed for this branch: the analysis falls back to the logged value
            continue
        fz = st = False
        for op, r in zip(ops, rs):
            h0 = span_hits(op, r, spec)
            if bool(h0) != bool(op.get("span_hits")):
                problems.append(f"t{i}: frozen recompute disagrees with logged span_hits for {op.get('name')}")
            fz |= bool(op.get("span_hits"))
            st |= bool(span_hits_strict(op, r, spec))
        if fz:
            frozen.append(i)
        if st and strict is not None:
            strict.append(i)
    return {"frozen_turns": frozen, "strict_turns": strict, "aligned": not problems, "problems": problems}
