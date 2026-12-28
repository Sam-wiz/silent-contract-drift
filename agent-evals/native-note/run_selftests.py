"""Run the native-note selftests, or skip them cleanly when the private environments are absent.

    python3 run_selftests.py

selftest_amend3.py and selftest_amend3b.py need the private Amendment 3 environments (c3y_envs.py), which are
published only as a hash (AMENDMENT_03_frozen.sha, entry PRIVATE:c3y_envs.py). Both selftests are pinned by
the frozen sha files, so they are left unchanged; this wrapper decides whether they can run. It looks for the file
at $C3Y_ENVS (default ~/drift-evals/private-envs/c3y_envs.py). If the file is absent it prints SKIP and exits 0.
If it is present, its sha256 must match the frozen hash; then both selftests run and the exit code is theirs.
"""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIVATE = Path(os.environ.get("C3Y_ENVS", Path.home() / "drift-evals" / "private-envs" / "c3y_envs.py"))
TESTS = ("selftest_amend3.py", "selftest_amend3b.py")


def frozen_hash():
    for line in (HERE / "AMENDMENT_03_frozen.sha").read_text().splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[1] == "PRIVATE:c3y_envs.py":
            return parts[0]
    return None


def main():
    if not PRIVATE.is_file():
        print(f"SKIP: {', '.join(TESTS)} need the private Amendment 3 environments (c3y_envs.py), which are not "
              "in the release (published only as a hash in AMENDMENT_03_frozen.sha). Set C3Y_ENVS to run them.")
        return 0
    want, got = frozen_hash(), hashlib.sha256(PRIVATE.read_bytes()).hexdigest()
    if want != got:
        print(f"FAIL: {PRIVATE.name} has sha256 {got[:16]}..., but AMENDMENT_03_frozen.sha pins {str(want)[:16]}...")
        return 1
    rc = 0
    for t in TESTS:
        print(f"== {t}")
        rc |= subprocess.run([sys.executable, t], cwd=HERE).returncode
    return rc


if __name__ == "__main__":
    sys.exit(main())
