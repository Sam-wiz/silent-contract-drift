"""Check every frozen-file lock in the repository with plain sha256.

  python3 -I tools/verify_locks.py [repo-root]

1. C5/C6: every hash in drift-v2/C5_FREEZE.json and C6_FREEZE.json, against the working tree.
2. R2-A: the 22 Appendix B pins of agent-evals/PROTOCOL_R2.md, against the files as committed at
   035168a8 (read with `git show`, so later edits on the branch do not matter).
3. Native note: the *_frozen.sha files, against the working tree. Entries marked PRIVATE: are
   environments that are not in the repository; they are listed as skipped, not as passed.

Exit status is 1 if any lock fails. Uses only the standard library and git.
"""
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

R2_COMMIT = "035168a8"
ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]).resolve()
AE = ROOT / "agent-evals"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def file_sha(p):
    return sha(p.read_bytes()) if p.is_file() else "MISSING"


def git_show(rel):
    r = subprocess.run(["git", "-C", str(ROOT), "show", f"{R2_COMMIT}:{rel}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None


def c5_c6():
    d2 = AE / "drift-v2"
    out = []
    for fz, keys in (("C5_FREEZE.json", ("files", "frozen_dependencies_sha256_unmodified_vs_parent")),
                     ("C6_FREEZE.json", ("files", "frozen_deps"))):
        m = json.loads((d2 / fz).read_text())
        for k in keys:
            for rel, want in m[k].items():
                got = file_sha((d2 / rel).resolve())
                out.append((f"{fz[:2]} {rel}", got == want, want, got))
    return out


def r2():
    proto = git_show("agent-evals/PROTOCOL_R2.md")
    if proto is None:
        return [("R2 PROTOCOL_R2.md", False, "present", f"missing at {R2_COMMIT}")]
    block = proto.decode().split("<!-- HASHES -->")[1].split("<!-- /HASHES -->")[0]
    out = []
    for rel, want in re.findall(r"\|\s*`([^`]+)`\s*\|\s*([0-9a-f]{16})\s*\|", block):
        b = git_show(f"agent-evals/{rel}")
        got = sha(b)[:16] if b is not None else "MISSING"
        out.append((f"R2 {rel}", got == want, want, got))
    return out


def native():
    out, skipped = [], []
    d = AE / "native-note"
    for f in sorted(d.glob("*_frozen.sha")):
        for line in f.read_text().splitlines():
            if not line.strip():
                continue
            want, name = line.split(None, 1)
            if name.startswith("PRIVATE:"):
                skipped.append(f"{f.name}: {name}")
                continue
            got = file_sha(d / name)
            out.append((f"NN {f.name}: {name}", got == want, want, got))
    return out, skipped


def main():
    groups = {"C5/C6 (working tree)": c5_c6(), f"R2-A Appendix B (at {R2_COMMIT})": r2()}
    nn, skipped = native()
    groups["native note (working tree)"] = nn
    bad = 0
    for g, rows in groups.items():
        ok = sum(r[1] for r in rows)
        print(f"{g}: {ok}/{len(rows)}")
        for name, good, want, got in rows:
            if not good:
                bad += 1
                print(f"  MISMATCH {name}: want {want[:16]} got {got[:16]}")
    for s in skipped:
        print(f"  skipped (not in repository): {s}")
    print("all locks hold" if not bad else f"{bad} lock(s) failed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
