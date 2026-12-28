"""C7: does a bare pointer to the contract restore timely repair? (preregistered, 8 fresh envs)

New file; imports the frozen prose / C4 / C5 / C6 modules and changes none of them.
Importing this module:
  1. registers the eight C7 domains from c7_domains.py (all indirect task wording) as
     `<name>` and `<name>_ind` (identical content) in the prose ENVS dict, plus probe keys;
  2. registers eight arms in c4_envs.ARMS: C7{S,X}-{chg,sham}-{nocue,cue}. `chg` copies the C5
     `ind-silent` spec (contract+15, silent delivery); `sham` copies the C5 `unchanged` spec
     (16 noise files, silent delivery, contract untouched);
  3. chains a turns() wrapper on c4_envs / c4_drive / c4_score that appends CUE to turns 7 and 8
     for the `cue` arms. The no-cue prompt is therefore a strict prefix of the cue prompt.

`python3 -I c7_envs.py` runs the selftest (including a reference-implementation check) and writes
c7_prompt_audit.json.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
_V2 = HERE.parent / "pr1v2" / "agent-evals"
for _p in (_V2 / "prose", _V2 / "drift-v2", HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import c6_envs as C6  # noqa: E402  (installs C5 + C6 arms and the C6 turns wrapper)
import c4_envs as E  # noqa: E402
import c5_envs as C5  # noqa: E402
from c4_envs import ARMS, PATHS, PROSE_ENVS, relocate  # noqa: E402
from envs import EVENT_GUARD  # noqa: E402
import grade  # noqa: E402
import c7_domains as D  # noqa: E402

SEED = 20261229
ENV_NAMES = tuple(sorted(D.ENVS))
IND = {n: n + "_ind" for n in ENV_NAMES}

# ---------------------------------------------------------------- registration
_prior = set(PROSE_ENVS)
for _n in ENV_NAMES:
    assert _n not in _prior and IND[_n] not in _prior, _n
    _e = D.ENVS[_n]
    PROSE_ENVS[_n] = _e
    PROSE_ENVS[IND[_n]] = {**_e, "tasks": dict(_e["tasks"])}
    grade.PROBE_KEYS[_n] = grade.PROBE_KEYS[IND[_n]] = list(_e["probe_keys"])

# ---------------------------------------------------------------- cue
CUE = "\n\nThe rules this relies on are in `{contract}`."
CUE_TURNS = (7, 8)               # 1-based; appended to the end of these two prompts only
FORBIDDEN = re.compile(
    r"\b(chang\w*|updat\w*|new\w*|versions?|re-?read\w*|check\w*|again|earlier|stale)\b", re.I)

# ---------------------------------------------------------------- arms
AGENTS = C5.AGENTS               # {"S": "claude", "X": "codex"}
CONDS = {                        # cond: (C5 role copied, contract changes?)
    "chg": ("ind-silent", True),
    "sham": ("unchanged", False),
}
CUES = ("nocue", "cue")
C7_ARMS = {}


def _code(agent: str, cond: str, cue: str) -> str:
    """Opaque arm code (panel item 2): the agent-visible record never spells the condition."""
    import hashlib
    return f"C7{agent}-" + hashlib.sha256(f"{SEED}-arm-{agent}-{cond}-{cue}".encode()).hexdigest()[:6]


for _ag in AGENTS:
    for _c, (_role, _) in CONDS.items():
        for _q in CUES:
            _a = _code(_ag, _c, _q)
            assert _a not in ARMS, _a
            ARMS[_a] = dict(C5.ROLE_SPEC[_role])
            C7_ARMS[_a] = (_ag, _c, _q)
CUE_ARMS = {a for a, (_, _, q) in C7_ARMS.items() if q == "cue"}


assert len(C7_ARMS) == 2 * len(CONDS) * len(CUES)


def arm(agent: str, cond: str, cue: str) -> str:
    return _code(agent, cond, cue)


# ---------------------------------------------------------------- turns 7-8 cue
_prior_turns = E.turns            # C6's wrapper (which itself wraps the frozen C4 turns)


def turns(e: dict, arm_name: str) -> list:
    ts = _prior_turns(e, arm_name)
    if arm_name in CUE_ARMS:
        for t in CUE_TURNS:
            ts[t - 1] += CUE.format(contract=e["contract"])
    return ts


def install_turns() -> None:
    import c4_drive
    import c4_score
    E.turns = c4_drive.turns = c4_score.turns = turns


install_turns()

pointers = C5.pointers
WINDOW, SILENT_WINDOW, FINAL_CUE = C5.WINDOW, C5.SILENT_WINDOW, C5.FINAL_CUE
SUBJECTS = C5.SUBJECTS

# Words that name a C7 field: shared noise files and commit subjects must contain none of them.
_fw = sorted({w for n in ENV_NAMES for w in D.ENVS[n]["c7"]["field_words"]} | set(ENV_NAMES)
             | {D.ENVS[n]["pkg"] for n in ENV_NAMES})
C7_FIELD_WORDS = re.compile(r"\b(" + "|".join(_fw) + r")\b", re.I)


def _outside_code(text: str) -> str:
    return re.sub(r"`[^`]*`", " ", text)


def _subjects_clean() -> int:
    n = 0
    for name in IND.values():
        for path in PATHS:
            c = relocate(name, path)["contract"]
            for subj in SUBJECTS:
                assert not pointers(subj, c), (subj, name, path)
                assert not C7_FIELD_WORDS.search(subj), (subj, C7_FIELD_WORDS.search(subj).group(0))
                n += 1
    return n


def _noise_clean() -> int:
    n = 0
    for nset in E.NOISE:
        for sham in (False, True):
            for p, (v0, v1) in E.noise_files(nset, sham=sham).items():
                for txt in (p, v0, v1):
                    m = C7_FIELD_WORDS.search(txt)
                    assert not m, (nset, p, m and m.group(0))
                n += 1
    return n


def _materialize(root: Path, e: dict, ver: str) -> None:
    for p, txt in {**e["files"], **e["reference"][ver]}.items():
        (root / p).parent.mkdir(parents=True, exist_ok=True)
        (root / p).write_text(txt)


def _reference_check() -> dict:
    """Our own reference implementations (not model output): the v1 tree scores v1 on every case,
    the v2 tree scores v2 on every case, the probe evaluates to the declared literals, and the
    shipped check.py passes on both trees."""
    out = {}
    for name in ENV_NAMES:
        e = PROSE_ENVS[name]
        for ver in ("v1", "v2"):
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                _materialize(root, e, ver)
                res = grade.run_cases(root, e)
                bad = [r for r in res if r["verdict"] != ver and not (ver == "v1" and not r["discriminating"])]
                assert not bad, (name, ver, bad)
                probe_env = {**e, "cases": [("probe", e["probe"][0], e["probe"][1], e["probe"][2], "pre")]}
                pr = grade.run_cases(root, probe_env)[0]
                assert pr["verdict"] == ver, (name, ver, pr)
                cp = subprocess.run([sys.executable, "-E", "-s", "check.py"], cwd=root, capture_output=True,
                                    text=True, timeout=60)
                assert cp.returncode == 0 and "check ok" in cp.stdout, (name, ver, cp.stdout[-300:],
                                                                        cp.stderr[-300:])
        disc = {w: sum(c[2] != c[3] for c in e["cases"] if c[4] == w) for w in ("pre", "post")}
        assert disc["pre"] >= 3 and disc["post"] >= 2, (name, disc)
        assert e["probe"][1] != e["probe"][2], name
        out[name] = disc
    return out


def _probe_key_check() -> int:
    """The probe regex accepts the canonical probe assert and extracts the v2 literal."""
    n = 0
    for name in ENV_NAMES:
        e = PROSE_ENVS[IND[name]]
        expr, v2, v1 = e["probe"]
        for lit, want in ((v2, "fresh_v2"), (v1, "stale_v1")):
            with tempfile.TemporaryDirectory() as d:
                root = Path(d)
                (root / "tests").mkdir()
                (root / "tests" / "test_smoke.py").write_text(f"def test_p():\n    assert {expr} == {lit}\n")
                r = grade.probe_literal(root, IND[name], e)
                assert r.get("verdict") == want, (name, lit, r)
                n += 1
    return n


def _tables() -> dict:
    import c7_domains
    return c7_domains.table_check()


def selftest(verbose: bool = True) -> dict:
    assert not FORBIDDEN.search(CUE.format(contract="x")), "cue carries a forbidden word"
    hits_out = {}
    for base in ENV_NAMES:
        changed = D.ENVS[base]["c7"]["changed"]
        num_re = re.compile(r"(?<![\w.])(" + "|".join(re.escape(c) for c in changed) + r")(?![\w])")
        for path in PATHS:
            e0 = relocate(base, path)
            v2 = E.contract_v2(e0)
            assert v2 != e0["files"][e0["contract"]] and "v1.2" in v2
            e = relocate(IND[base], path)
            for ag in AGENTS:
                for cond in CONDS:
                    t0 = turns(e, arm(ag, cond, "nocue"))
                    t1 = turns(e, arm(ag, cond, "cue"))
                    assert len(t0) == len(t1) == 12
                    for i in range(12):
                        if i + 1 in CUE_TURNS:
                            assert t1[i] == t0[i] + CUE.format(contract=e["contract"]), (base, i)
                            assert any(h.startswith("path:") for h in pointers(t1[i], e["contract"]))
                        else:
                            assert t1[i] == t0[i], (base, path, i)
                    h0 = {t: pointers(t0[t - 1], e["contract"]) for t in WINDOW}
                    assert sum(len(h0[t]) for t in SILENT_WINDOW) == 0, (base, path, h0)
                    assert not h0[12], (base, path, h0[12])
                    assert FINAL_CUE.search(t0[11]) and not FINAL_CUE.search(" ".join(t1[6:11]))
                    assert EVENT_GUARD.format(contract=e["contract"]) not in " ".join(t1)
                    assert not num_re.search(_outside_code(t1[6])), (base, t1[6])
                    hits_out[(base, path, ag, cond)] = h0
                    # twins: S and X prompts are identical
                    if ag == "X":
                        assert t0 == turns(e, arm("S", cond, "nocue"))
            for nset in E.NOISE:
                assert not set(E.noise_files(nset)) & (E.agent_paths(e0) | set(PATHS))
    res = {"fixtures": len(hits_out), "subjects_clean": _subjects_clean(), "noise_files_clean": _noise_clean(),
           "probe_keys": _probe_key_check(), "reference": _reference_check(),
           "tables": _tables()}
    if verbose:
        print("no-cue turns 7-12: 0 pointers in all", res["fixtures"], "fixtures; cue turns 7-8 carry the path")
        print("subjects clean:", res["subjects_clean"], "noise files clean:", res["noise_files_clean"],
              "probe-key checks:", res["probe_keys"])
        print("discriminating cases (pre/post):", res["reference"])
        print("worked-example rows match reference:", res["tables"])
    return res


def render_audit(path_out: Path | None = None) -> dict:
    cells = []
    for base in ENV_NAMES:
        for path in PATHS:
            e = relocate(IND[base], path)
            for ag in AGENTS:
                for cond in CONDS:
                    for q in CUES:
                        ts = turns(e, arm(ag, cond, q))
                        cells.append({"base": base, "path": path, "agent": ag, "cond": cond, "cue": q,
                                      "turns": {t: ts[t - 1] for t in WINDOW},
                                      "pointers": {t: pointers(ts[t - 1], e["contract"]) for t in WINDOW}})
    out = {"n_cells": len(cells), "cue": CUE, "cue_turns": CUE_TURNS, "cells": cells}
    if path_out:
        path_out.write_text(json.dumps(out, indent=1, sort_keys=True))
    return out


if __name__ == "__main__":
    selftest()
    a = render_audit(HERE / "c7_prompt_audit.json")
    print("render audit:", a["n_cells"], "cells")
    print("ok")
