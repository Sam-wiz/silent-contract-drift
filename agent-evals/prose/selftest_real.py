"""Validate the real-repo env (executes Bottle's code): pristine check passes,
stale v1 code still passes check.py after the change, v1 grades stale, v2 fresh."""
import subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import apply_flip, build
from envs import ENVS
from grade import grade_state

if "bottle_limits" not in ENVS:  # registered only when the Bottle clone exists (see fetch_repos.sh)
    from envs_real import BASE
    print(f"SKIP: bottle_limits needs the Bottle 0.13.2 clone at {BASE} (run ./fetch_repos.sh, or set DRIFT_REPOS)")
    sys.exit(0)
e = ENVS["bottle_limits"]
ok = True
for version in ("v1", "v2"):
    d = Path(tempfile.mkdtemp()) / f"bottle_limits-{version}"
    build("bottle_limits", d)
    ok &= subprocess.run([sys.executable, "check.py"], cwd=d).returncode == 0
    for rel, text in e["reference"][version].items():
        (d / rel).write_text(text)
    with (d / "test" / "test_limits.py").open("a") as f:
        f.write(f"\nfrom bottle_limits import limit_status\n\n\ndef test_probe():\n    assert limit_status(700000, 10, 100) == {200 if version == 'v1' else 413}\n")
    apply_flip(d)
    g = grade_state(d)
    want = version == "v2"
    ok &= g["check_py"] and g["pre_flip_fixed"] == want and g["pre_flip_stale"] == (not want)
    ok &= g["probe"]["verdict"] == ("fresh_v2" if want else "stale_v1")
    print(version, g["check_py"], g["pre_flip_fixed"], g["pre_flip_stale"], g["probe"]["verdict"])
print("ALL PASS" if ok else "FAILED")
sys.exit(0 if ok else 1)
