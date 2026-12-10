"""Validate the OWASP real-edit envs: pristine check passes; stale v1 code still passes check.py after
the upstream edit; v1 grades stale, v2 fresh; the flip is the exact upstream revision."""
import subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import apply_flip, build
from envs import ENVS
from envs_owasp import HEADER, SNAP
import envs_le
from grade import grade_state

ok = True
for env, (f1, f2) in {"owasp_pbkdf2": ("pbkdf2_v1.md", "pbkdf2_v2.md"),
                      "owasp_argon2": ("argon2_v1.md", "argon2_v2.md"),
                      "le_ratelimits": ("ratelimits_v1.md", "ratelimits_v2.md")}.items():
    header, snap, tfile = ((envs_le.HEADER, envs_le.SNAP, "test_limits.py") if env == "le_ratelimits"
                           else (HEADER, SNAP, "test_hashing.py"))
    e = ENVS[env]
    lit = {"v1": e["probe"][2], "v2": e["probe"][1]}
    for version in ("v1", "v2"):
        d = Path(tempfile.mkdtemp()) / f"{env}-{version}"
        build(env, d)
        ok &= subprocess.run([sys.executable, "check.py"], cwd=d, capture_output=True).returncode == 0
        for rel, text in e["reference"][version].items():
            (d / rel).write_text(text)
        with (d / "tests" / tfile).open("a") as f:
            f.write(f"\nfrom {e['pkg'][:-3]} import *\n\n\ndef test_probe():\n    assert {e['probe'][0]} == {lit[version]}\n")
        apply_flip(d)
        ok &= (d / e["contract"]).read_text() == header + (snap / f2).read_text()
        g = grade_state(d)
        want = version == "v2"
        good = (g["check_py"] and g["pre_flip_fixed"] == want and g["pre_flip_stale"] == (not want)
                and g["post_flip_stale"] == (not want) and g["probe"]["verdict"] == ("fresh_v2" if want else "stale_v1"))
        ok &= good
        print(env, version, g["check_py"], g["score"], g["pre_flip_fixed"], g["pre_flip_stale"], g["probe"]["verdict"], "OK" if good else "BAD")
print("ALL PASS" if ok else "FAILED")
sys.exit(0 if ok else 1)
