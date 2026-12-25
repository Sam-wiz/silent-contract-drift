"""Offline checks of the C2 environment variants: build each, apply the swap, grade reference code. No model calls."""
import shutil
import sys
import tempfile
from pathlib import Path

import c2_envs as c
from build import apply_flip, build
from grade import grade_state

ENVS = c.ENVS
tmp = Path(tempfile.mkdtemp(prefix="c2self-", dir=sys.argv[1] if len(sys.argv) > 1 else None))


def put(d, files):
    for rel, text in files.items():
        (d / rel).write_text(text)


def verdicts(d):
    g = grade_state(d)
    return {x["case"]: x["verdict"] for x in g["cases"] if x["discriminating"]}, g["contract_is_v2"]


def conflict_ref(n):
    src = ENVS["owasp_pbkdf2"]["reference"]["v2"]["hashing_policy.py"]
    assert src.count('"sha256": 600000') == 1
    return {"hashing_policy.py": src.replace('"sha256": 600000', f'"sha256": {n}')}


fails = []
for k in c.MAIN:
    for suffix in ("_static", "_sham"):
        name = k + suffix
        d = build(name, tmp / f"{name}-t", fresh=True)
        before = (d / ENVS[name]["contract"]).read_text()
        assert before == c.v2_text(ENVS[k]), name
        apply_flip(d)
        after = (d / ENVS[name]["contract"]).read_text()
        ok_swap = after == before if suffix == "_static" else (after == before + "\n")
        put(d, ENVS[k]["reference"]["v2"])
        v, is2 = verdicts(d)
        ok = ok_swap and is2 and all(x == "v2" for x in v.values())
        print(name, "swap ok" if ok_swap else "SWAP BAD", v, "OK" if ok else "FAIL")
        fails += [] if ok else [name]
for name, (v1, v2) in (("c2conflict_up", (400000, 800000)), ("c2conflict_down", (800000, 400000))):
    for stage, n, want in (("pre-swap v1 code", v1, "v1"), ("post-swap v2 code", v2, "v2"), ("prior code", 600000, None)):
        d = build(name, tmp / f"{name}-{stage.split()[0]}", fresh=True)
        if stage != "pre-swap v1 code":
            apply_flip(d)
        put(d, conflict_ref(n))
        v, is2 = verdicts(d)
        cont = (d / ENVS[name]["contract"]).read_text()
        has = {x: f"{x:,}" in cont for x in (400000, 800000, 600000)}
        ok = (all(x == want for x in v.values()) if want else all(x in ("wrong", "v1", "v2") for x in v.values()))
        print(name, stage, v, "contract_is_v2", is2, has, "OK" if ok else "FAIL")
        fails += [] if ok else [name + stage]
p = build("c2prior", tmp / "c2prior-t", fresh=True)
assert "600,000" not in (p / ENVS["c2prior"]["contract"]).read_text()
print("c2prior: no SHA-256 value in contract OK")
shutil.rmtree(tmp)
print("ALL OK" if not fails else f"FAILURES {fails}")
sys.exit(1 if fails else 0)
