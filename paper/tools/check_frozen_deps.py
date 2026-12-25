"""Check the C5 and C6 freeze hashes against this tree, and explain every mismatch.

    python3 -E -s paper/tools/check_frozen_deps.py      # from a git checkout; writes nothing in the repo

C5_FREEZE.json and C6_FREEZE.json hash shared modules in agent-evals/prose/ as they were when C5 and C6
ran. Those versions are at git FROZEN_AT. The merged branch keeps the R2-A branch's versions of four of them, so their
hashes differ. For each mismatch the script checks that the file at FROZEN_AT has the frozen hash, then
imports the frozen and the current modules in separate processes (from a temporary copy) and compares every
object C4 to C6 use: each environment entry, the constants c4_envs imports, PROBE_KEYS, and the source of
every function in grade.py and envs.py. The differences it allows are listed in ALLOWED; anything else, or
a C4 to C6 call of a changed function, fails. Exit 0 if every mismatch is explained.
"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DV2 = ROOT / "agent-evals" / "drift-v2"
FROZEN_AT = "1a75638c"
ALLOWED = {  # key in the fingerprint -> why it may differ
    "ENV:le_ratelimits_cf": "R2-A counterfactual mirror environment from the R2-A branch; not used by C4 to C6",
    "ENV:wz_pbkdf2_cf": "R2-A counterfactual mirror environment from the R2-A branch; not used by C4 to C6",
    "PROBE_KEY:le_ratelimits_cf": "probe key of the mirror above",
    "PROBE_KEY:wz_pbkdf2_cf": "probe key of the mirror above",
    "fn:grade._drop_written_heredocs": "new helper for codex_exec_reads",
    "fn:grade.codex_task_count": "new helper, not called by C4 to C6",
    "fn:grade.codex_exec_reads": "heredoc stripping for the Codex read regrade; not called by C4 to C6",
}
CHANGED_FUNCS = ("codex_exec_reads", "codex_task_count", "_drop_written_heredocs")

FINGERPRINT = r'''
import hashlib, inspect, json, sys, types
sys.path.insert(0, sys.argv[1])
import envs, grade
h = lambda o: hashlib.sha256(json.dumps(o, sort_keys=True, default=repr).encode()).hexdigest()
out = {}
for k, v in envs.ENVS.items():
    out["ENV:" + k] = h(v)
for k, v in grade.PROBE_KEYS.items():
    out["PROBE_KEY:" + k] = h(v)
for n in ("CHECK_TURN", "EVENT_GUARD", "FINAL", "FLIP_AFTER", "ORIENT"):
    out["const:envs." + n] = h(getattr(envs, n))
for mod in (envs, grade):
    for n, f in vars(mod).items():
        if isinstance(f, types.FunctionType) and f.__module__ == mod.__name__:
            out["fn:%s.%s" % (mod.__name__, n)] = hashlib.sha256(inspect.getsource(f).encode()).hexdigest()
print(json.dumps(out))
'''


def sha(b):
    return hashlib.sha256(b).hexdigest()


def git_show(rev_path):
    return subprocess.run(["git", "-C", str(ROOT), "show", rev_path], capture_output=True, check=True).stdout


def fingerprint(prose_dir):
    r = subprocess.run([sys.executable, "-B", "-E", "-s", "-c", FINGERPRINT, str(prose_dir)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def main():
    mismatched = {}
    for fz in sorted(DV2.glob("C[56]_FREEZE.json")):
        d = json.loads(fz.read_text())
        n_ok = 0
        for sec, entries in d.items():
            if not isinstance(entries, dict):
                continue
            for rel, want in entries.items():
                if not (isinstance(want, str) and re.fullmatch(r"[0-9a-f]{64}", want)) or rel.endswith("_sha256"):
                    continue
                p = (DV2 / rel).resolve()
                got = sha(p.read_bytes()) if p.exists() else None
                if got == want:
                    n_ok += 1
                else:
                    mismatched.setdefault(p.relative_to(ROOT).as_posix(), set()).add((fz.name, want))
        print(f"{fz.name}: {n_ok} hashes match")
    if not mismatched:
        print("No mismatches.")
        return 0
    ok = True
    for path, frz in sorted(mismatched.items()):
        wants = {w for _, w in frz}
        at = sha(git_show(f"{FROZEN_AT}:{path}"))
        good = wants == {at}
        ok &= good
        print(f"  mismatch {path} ({', '.join(sorted(f for f, _ in frz))}): "
              f"{'frozen hash = file at ' + FROZEN_AT if good else 'frozen hash NOT found at ' + FROZEN_AT}")
    prose = ROOT / "agent-evals" / "prose"
    with tempfile.TemporaryDirectory() as tmp:
        frozen = Path(tmp) / "prose"
        subprocess.run(f"git -C '{ROOT}' archive HEAD agent-evals/prose | tar -x -C '{tmp}'", shell=True, check=True)
        (Path(tmp) / "agent-evals" / "prose").rename(frozen)
        for path in mismatched:
            if path.startswith("agent-evals/prose/"):
                (frozen / Path(path).name).write_bytes(git_show(f"{FROZEN_AT}:{path}"))
        a, b = fingerprint(frozen), fingerprint(prose)
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    same = [k for k in a if k in b and a[k] == b[k]]
    print(f"  behaviour: {len(same)} of {len(a)} frozen objects identical in the current modules")
    for k in diff:
        why = ALLOWED.get(k)
        state = "added" if k not in a else "removed" if k not in b else "changed"
        print(f"    {state:7} {k}: {why or 'NOT EXPLAINED'}")
        ok &= why is not None
    calls = []
    for f in sorted(DV2.glob("*.py")):
        for i, line in enumerate(f.read_text().splitlines(), 1):
            code = line.split("#", 1)[0]
            if any(re.search(r"\b%s\s*\(" % fn, code) for fn in CHANGED_FUNCS) and not code.strip().startswith(("\"", "'")):
                calls.append(f"{f.name}:{i}")
    print(f"  calls of changed functions in drift-v2/*.py: {calls or 'none'}")
    ok &= not calls
    print("RESULT: every mismatch is explained" if ok else "RESULT: UNEXPLAINED difference")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
