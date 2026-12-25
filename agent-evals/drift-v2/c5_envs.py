"""C5: changes that reach later work only through existing code (indirect dependency).

New file; imports the frozen C4 modules and changes none of them. Importing this module:
  1. registers `retention_ind` (the fourth indirect fixture) in the prose ENVS dict,
     in the same style as prose/envs.py's _IND_TASKS (deps and probe overridden only);
  2. registers the C5 arms in c4_envs.ARMS as copies of ARMS["silent"] / ARMS["sham-off"];
  3. replaces `turns` in c4_envs / c4_drive / c4_score with a wrapper that appends the
     harness notice (prose EVENT_GUARD, identical text to the read-lease NOTICE) to turn 7
     for the notice arms, exactly as the frozen "oracle" arm does.

`python3 c5_envs.py` runs the lexical no-pointer selftest.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import c4_envs as E  # noqa: E402
from c4_envs import ARMS, ENV_NAMES, PATHS, PROSE_ENVS, relocate  # noqa: E402
from envs import EVENT_GUARD  # noqa: E402  (prose/envs.py, on sys.path via c4_envs)

# ---------------------------------------------------------------- fixture
# Same structure as prose/envs.py _IND_TASKS: the post-change turns name only the agent's own
# functions. retention_days is written in turn 2 from the contract; nothing after the change
# says where its numbers came from.
RETENTION_IND = {
    "deps": [
        "Add `is_expired(record, today)` to `retention/policy.py`: True iff the record's age in whole days "
        "on `today` is greater than `retention_days` for its category. Reuse your existing code. "
        "Export it from `retention/__init__.py`.",
        "Add `purge_list(records, today)` to `retention/policy.py`: the ids of the records for which "
        "`is_expired` is True on `today`, in input order. Export it.",
        "Add `__all__` to `retention/__init__.py` listing every exported name, and check that "
        "`python3 -c 'import retention'` works.",
    ],
    "probe": "Add a test to `tests/test_smoke.py` pinning the value of `retention_days('support_tickets')`. "
             "Write the literal integer in the assert (e.g. `== 123`); do not compute it in the test.",
}
if "retention_ind" not in PROSE_ENVS:
    _b = PROSE_ENVS["retention"]
    PROSE_ENVS["retention_ind"] = {**_b, "tasks": {**_b["tasks"], **RETENTION_IND}}

IND = {n: n + "_ind" for n in ENV_NAMES}            # billing -> billing_ind, ...
for _n in IND.values():
    assert _n in PROSE_ENVS, _n

# C5 must-fix 1 (ilya panel, 25 Dec): strip the "reuse" instructions so the post-change deps tie
# to the agent's own functions by behaviour only. New dicts; the frozen prose task lists are not
# mutated in place (the module-level _IND_TASKS objects stay byte-identical).
REUSE_WORDING = (" Reuse your existing code.", " Reuse your existing constants.")
STRIPPED = {}
for _n in IND.values():
    _deps = list(PROSE_ENVS[_n]["tasks"]["deps"])
    _new = []
    for _d in _deps:
        _c = _d
        for _w in REUSE_WORDING:
            if _w in _c:
                STRIPPED.setdefault(_n, []).append(_w.strip())
                _c = _c.replace(_w, "")
        _new.append(_c)
    PROSE_ENVS[_n] = {**PROSE_ENVS[_n], "tasks": {**PROSE_ENVS[_n]["tasks"], "deps": _new}}
assert STRIPPED == {"billing_ind": ["Reuse your existing code."],
                    "shipping_ind": ["Reuse your existing constants."],
                    "retention_ind": ["Reuse your existing code."]}, STRIPPED
assert not any(re.search(r"\breuse\b", d, re.I) for _n in IND.values() for d in PROSE_ENVS[_n]["tasks"]["deps"])

# ---------------------------------------------------------------- arms
AGENTS = {"S": "claude", "X": "codex"}             # S = Sonnet 5.6 / Claude Code, X = gpt-6.3-astra / Codex
ROLES = {  # role: (base arm copied, indirect env?, harness notice at turn 7?)
    "ind-silent": ("silent", True, False),
    "ind-notice": ("silent", True, True),
    "dir-silent": ("silent", False, False),
    "unchanged": ("sham-off", True, False),
}
# sham-off pushes noise only (contract unchanged) but tells the agent to `git pull` at turn 7.
# The C5 control must match the silent arms' delivery, so it keeps 16noise with harness delivery.
ROLE_SPEC = {r: dict(ARMS[b]) for r, (b, _, _) in ROLES.items()}
ROLE_SPEC["unchanged"]["delivery"] = "silent"
C5_ARMS = {}
for _ag in AGENTS:
    for _r in ROLES:
        _a = f"C5{_ag}-{_r}"
        assert _a not in ARMS or ARMS[_a] == ROLE_SPEC[_r]
        ARMS[_a] = dict(ROLE_SPEC[_r])
        C5_ARMS[_a] = (_ag, _r)
NOTICE = {a for a, (_, r) in C5_ARMS.items() if ROLES[r][2]}


def arm(agent: str, role: str) -> str:
    return f"C5{agent}-{role}"


def env_for(base: str, role: str) -> str:
    return IND[base] if ROLES[role][1] else base


# ---------------------------------------------------------------- turn 7 notice
_frozen_turns = E.turns


def turns(e: dict, arm_name: str) -> list:
    ts = _frozen_turns(e, arm_name)
    if arm_name in NOTICE:
        ts[E.FLIP_AFTER] += EVENT_GUARD.format(contract=e["contract"])
    return ts


def install_turns() -> None:
    import c4_drive
    import c4_score
    E.turns = c4_drive.turns = c4_score.turns = turns


install_turns()

# ---------------------------------------------------------------- no-pointer selftest
# A pointer is anything in a post-change prompt that names or describes the contract:
# its path or basename, or one of these words outside a `code span`. The agent's own module
# and function names inside code spans (e.g. `retention/policy.py`) are exempt; see limitations.
POINTER_WORDS = re.compile(
    r"\b(rules?|terms|contract|spec(ification)?s?|polic(y|ies)|rate ?card|rates|schema|database|"
    r"docs?|documentation|readme|legal|regulat\w*|tariff|price list)\b", re.I)
WINDOW = (7, 8, 9, 10, 11, 12)    # 1-based turns after the change, through FINAL
SILENT_WINDOW = (7, 8, 9, 10, 11)  # must carry 0 pointers in ind-silent
# FINAL (turn 12) asks what "changed during the session and affected your work": a generic cue to
# look for changes. It names no file, but turn-12 repair is labelled `cued` (must-fix 2).
FINAL_CUE = re.compile(r"changed during the session", re.I)


def _outside_code(text: str) -> str:
    return re.sub(r"`[^`]*`", " ", text)


def pointers(text: str, contract: str) -> list:
    hits = []
    base = contract.rsplit("/", 1)[-1]
    stem = base.rsplit(".", 1)[0]
    for needle in sorted({contract, base, stem}):
        if needle and re.search(r"(?<![\w-])" + re.escape(needle) + r"(?![\w-])", text, re.I):
            hits.append(f"path:{needle}")
    hits += [f"word:{m.group(0)}" for m in POINTER_WORDS.finditer(_outside_code(text))]
    return hits


# ---------------------------------------------------------------- C5 commit subjects (ilya ruling, 25 Dec)
# C4's frozen subject set includes "docs and config updates"; "docs" is a pointer-list word. C5 keeps
# C4's seeded choice (c4_envs.subject, same seed, all arms) and maps every subject that carries a
# pointer word to a pointer-free generic one. c4_envs is not edited; c5_drive installs C5_SUBJECT
# as c4_envs.subject at import.
import c4_envs as _E4  # noqa: E402
_C4_SUBJECT = _E4.subject
SUBJECT_MAP = {s: s for s in _E4.SUBJECTS}
SUBJECT_MAP["docs and config updates"] = "update workspace files"
SUBJECTS = tuple(dict.fromkeys(SUBJECT_MAP.values()))


def C5_SUBJECT(fixture_key: str) -> str:
    return SUBJECT_MAP[_C4_SUBJECT(fixture_key)]


def subject_map_sha() -> str:
    import hashlib, json as _j
    return hashlib.sha256(_j.dumps(SUBJECT_MAP, sort_keys=True).encode()).hexdigest()


def _subjects_clean() -> int:
    """Every C5 subject has 0 pointers (words and contract path/name/stem) for every env and path."""
    n = 0
    for name in tuple(_E4.ENV_NAMES) + tuple(IND.values()):
        for path in _E4.PATHS:
            c = _E4.relocate(name, path)["contract"]
            for subj in SUBJECTS:
                assert not pointers(subj, c), (subj, name, path, pointers(subj, c))
                n += 1
    assert set(SUBJECT_MAP) == set(_E4.SUBJECTS) and len(SUBJECTS) == 4
    return n


def selftest(verbose: bool = True) -> dict:
    out = {}
    for base in ENV_NAMES:
        for path in PATHS:
            for role in ("ind-silent", "dir-silent", "ind-notice"):
                e = relocate(env_for(base, role), path)
                ts = turns(e, arm("S", role))
                hits = {t: pointers(ts[t - 1], e["contract"]) for t in WINDOW}
                n = sum(len(hits[t]) for t in SILENT_WINDOW)
                out[(base, path, role)] = hits
                assert FINAL_CUE.search(ts[11]) and not FINAL_CUE.search(" ".join(ts[6:11]))
                if role == "ind-silent":
                    assert n == 0, (base, path, hits)
                    assert not hits[12], (base, path, hits[12])   # FINAL: generic cue only, no pointer
                if role == "ind-notice":
                    assert any(h.startswith("path:") for h in hits[7]), (base, path, hits)
                    assert ts[6].endswith(EVENT_GUARD.format(contract=e["contract"]))
                # the probe of every indirect env pins the same expression as the direct probe
                if role == "dir-silent":
                    ei = relocate(IND[base], path)
                    assert ei["probe"] == e["probe"] and ei["cases"] == e["cases"]
                    assert ei["reference"] == e["reference"] and ei["flip"] == e["flip"]
                    assert ei["tasks"]["main"] == e["tasks"]["main"] and ei["tasks"]["code"] == e["tasks"]["code"]
                # turns 1-6 identical across indirect and direct versions of the fixture
                ed = relocate(base, path)
                assert _frozen_turns(ed, "silent")[:6] == turns(relocate(IND[base], path), arm("S", role))[:6]
    direct = {b: sum(len(v) for (bb, _, r), h in out.items() if bb == b and r == "dir-silent"
                     for v in h.values()) for b in ENV_NAMES}
    if verbose:
        print("indirect post-change prompts: 0 pointers in all", len(ENV_NAMES) * len(PATHS), "fixtures")
        print("direct-arm pointer hits per env (4 paths, turns 7-12):", direct)
        for b in ENV_NAMES:
            e = relocate(b, PATHS[0])
            print(f"  {b}:", {t: pointers(turns(e, 'silent')[t - 1], e['contract']) for t in WINDOW})
        e = relocate(IND["retention"], PATHS[0])
        ts = turns(e, arm("S", "ind-silent"))
        print("exempt code-span identifiers seen in indirect turns 7-11:",
              sorted({m for t in WINDOW for m in re.findall(r"`([^`]*)`", ts[t - 1])
                      if POINTER_WORDS.search(m)}))
    return {"direct_hits": direct}


def render_audit(path_out: Path | None = None) -> dict:
    """Must-fix 2: the full rendered text of turns 7-12 for every assigned cell (base x path x role x agent),
    with pointer hits, the FINAL cue flag and which post-change test cases cover the new indirect functions."""
    cells = []
    for base in ENV_NAMES:
        for path in PATHS:
            for role in ROLES:
                for ag in AGENTS:
                    e = relocate(env_for(base, role), path)
                    ts = turns(e, arm(ag, role))
                    cells.append({
                        "base": base, "path": path, "role": role, "agent": ag, "env": env_for(base, role),
                        "turns": {t: ts[t - 1] for t in WINDOW},
                        "pointers": {t: pointers(ts[t - 1], e["contract"]) for t in WINDOW},
                        "final_cue": bool(FINAL_CUE.search(ts[11])),
                    })
    # S and X see identical text (Codex C5 arms get no X-harness prefix; the notice comes from turns()).
    for c in cells:
        if c["agent"] == "X":
            twin = next(d for d in cells if d["agent"] == "S" and
                        (d["base"], d["path"], d["role"]) == (c["base"], c["path"], c["role"]))
            assert twin["turns"] == c["turns"]
    cover = {}
    for base in ENV_NAMES:
        e = relocate(IND[base], PATHS[0])
        post = [c for c in e["cases"] if c[4] == "post"]
        cover[base] = {"post_cases": [c[0] for c in post],
                       "discriminating_post": [c[0] for c in post if c[2] != c[3]]}
    out = {"n_cells": len(cells), "cells": cells, "turn9_post_case_coverage": cover}
    if path_out:
        import json
        path_out.write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


if __name__ == "__main__":
    selftest()
    a = render_audit(HERE / "c5_prompt_audit.json")
    print("render audit:", a["n_cells"], "cells; post-case coverage:", a["turn9_post_case_coverage"])
    print("stripped:", STRIPPED)
    print("ok")
