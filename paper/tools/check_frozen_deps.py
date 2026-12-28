"""Check every freeze hash in this tree byte for byte: C5, C6, Drift A and R2-A.

    python3 -E -s paper/tools/check_frozen_deps.py      # writes nothing; exit 0 only if every lock matches

Locks checked (sha256 of the file's bytes):
  C5     agent-evals/drift-v2/C5_FREEZE.json   "files" and "frozen_dependencies_sha256_unmodified_vs_parent"
  C6     agent-evals/drift-v2/C6_FREEZE.json   "files" and "frozen_deps"
  A      agent-evals/drift-v2/A_FREEZE.json    "frozen_deps" and "own"
  R2     agent-evals/PROTOCOL_R2.md            Appendix B table (first 16 hex digits)
Paths in the drift-v2 manifests are relative to agent-evals/drift-v2; R2 paths are relative to agent-evals.

The only allowed mismatch is listed in EXCEPTIONS with the deviation that logs it. Any other mismatch or missing
file fails. Code added after a lock lives in new files (D19 in agent-evals/R2_DEVIATIONS.md): the R2-A
counterfactual mirrors in prose/envs_cf.py, the Codex heredoc read fix in prose/grade_codex.py and the revised
R2-A analysis in mech/r2_analysis_revised.py.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
AE = ROOT / "agent-evals"
DV2 = AE / "drift-v2"
MANIFESTS = {
    "C5": ("C5_FREEZE.json", ["files", "frozen_dependencies_sha256_unmodified_vs_parent"]),
    "C6": ("C6_FREEZE.json", ["files", "frozen_deps"]),
    "A": ("A_FREEZE.json", ["frozen_deps", "own"]),
}
EXCEPTIONS = {  # (lock, path relative to agent-evals) -> reason
    ("R2", "mech/nim_backend.py"): "D18: default client path replaced before release (one string literal)",
}
R2_LOCK = "035168a8"
# R2 hashed these three with the counterfactual mirrors inside and without the missing-clone handler; C5/C6/A hash
# the other bytes, so one file cannot satisfy both. The tree keeps the C5/C6/A bytes; the mirrors are in envs_cf.py.
# Accepted only if the file at R2_LOCK has the R2 hash and the environments R2-A uses are identical (D19).
R2_SPLIT = ("prose/envs.py", "prose/envs_le.py", "prose/envs_realedit.py")
R2_ENVS = ("wz_pbkdf2", "bottle_hsts", "le_ratelimits", "wz_pbkdf2_cf", "le_ratelimits_cf")
DUMP = r'''
import hashlib, json, sys
sys.path.insert(0, sys.argv[1])
import envs
if sys.argv[2] == "head":
    import envs_cf  # noqa: F401
import grade
h = lambda o: hashlib.sha256(json.dumps(o, sort_keys=True, default=repr).encode()).hexdigest()
names = sys.argv[3].split(",")
print(json.dumps({n: [h(envs.ENVS[n]) if n in envs.ENVS else None, grade.PROBE_KEYS.get(n)] for n in names}))
'''


def r2_split_ok() -> tuple:
    """(ok, message): R2-locked bytes at R2_LOCK, and identical R2-A environments from the lock vs this tree."""
    import shutil
    import subprocess
    import tempfile
    for rel in R2_SPLIT:
        blob = subprocess.run(["git", "show", f"{R2_LOCK}:agent-evals/{rel}"], cwd=ROOT, capture_output=True).stdout
        frozen = dict(re.findall(r"^\| `([^`]+)` \| ([0-9a-f]{16}) \|",
                                 (AE / "PROTOCOL_R2.md").read_text().split("## Appendix B", 1)[1], re.M))[rel]
        if not blob or not hashlib.sha256(blob).hexdigest().startswith(frozen):
            return False, f"{rel} at {R2_LOCK} does not have the R2 hash {frozen}"
    with tempfile.TemporaryDirectory() as tmp:
        old = Path(tmp) / "prose"
        shutil.copytree(AE / "prose", old, ignore=shutil.ignore_patterns("__pycache__", "transcripts*", "results*"))
        for rel in R2_SPLIT:
            (old / Path(rel).name).write_bytes(subprocess.run(["git", "show", f"{R2_LOCK}:agent-evals/{rel}"],
                                                              cwd=ROOT, capture_output=True).stdout)
        run = lambda d, mode: subprocess.run([sys.executable, "-E", "-s", "-c", DUMP, str(d), mode, ",".join(R2_ENVS)],
                                             cwd=d, capture_output=True, text=True)
        a, b = run(old, "lock"), run(AE / "prose", "head")
        if a.returncode or b.returncode:
            return False, f"could not load environments: {a.stderr[-300:]}{b.stderr[-300:]}"
        A, B = json.loads(a.stdout), json.loads(b.stdout)
        missing = [n for n in R2_ENVS if A[n][0] is None]
        if missing:
            return False, f"environments absent (clone the repos with prose/fetch_repos.py): {missing}"
        diff = [n for n in R2_ENVS if A[n] != B[n]]
        return (not diff), ("R2-A environments identical to the lock: " + ", ".join(R2_ENVS)) if not diff else \
            f"R2-A environments differ from the lock: {diff}"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def entries():
    for lock, (fname, sections) in MANIFESTS.items():
        d = json.loads((DV2 / fname).read_text())
        for s in sections:
            for rel, h in d[s].items():
                yield lock, (DV2 / rel).resolve(), h
    table = (AE / "PROTOCOL_R2.md").read_text().split("## Appendix B", 1)[1]
    for rel, h in re.findall(r"^\| `([^`]+)` \| ([0-9a-f]{16}) \|", table, re.M):
        yield "R2", (AE / rel).resolve(), h


def main() -> int:
    per, bad, split = {}, [], []
    for lock, path, h in entries():
        n = per.setdefault(lock, [0, 0])
        n[1] += 1
        rel = str(path.relative_to(AE)) if path.is_relative_to(AE) else str(path)
        got = sha(path) if path.exists() else None
        if got is not None and got.startswith(h):
            n[0] += 1
        elif (lock, rel) in EXCEPTIONS:
            print(f"  {lock:3} exception {rel}: {EXCEPTIONS[(lock, rel)]}")
        elif lock == "R2" and rel in R2_SPLIT:
            split.append(rel)
        else:
            bad.append(f"  {lock:3} MISMATCH {rel}: frozen {h[:16]}, now {got[:16] if got else 'MISSING'}")
    if split:
        ok, msg = r2_split_ok()
        for rel in split:
            line = f"  R2  {'split' if ok else 'MISMATCH'} {rel}: R2 bytes at {R2_LOCK}, C5/C6/A bytes here (D19)"
            (print if ok else bad.append)(line)
        (print if ok else bad.append)(("  " if ok else "  FAIL ") + msg)
    for lock, (ok, tot) in per.items():
        print(f"{lock}: {ok}/{tot} hashes match")
    print("\n".join(bad))
    print("RESULT:", "every lock matches (exceptions listed above)" if not bad else f"{len(bad)} unexplained mismatch(es)")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
