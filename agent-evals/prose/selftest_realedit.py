"""Validate the real-repo + real-edit envs (envs_realedit): pristine check passes; the flip is the exact
upstream revision; stale v1 code still passes check.py after the edit; v1 grades stale and v2 fresh;
the Werkzeug maintainers' own post-edit test passes on v2 and fails on v1. Also the round-2 counterfactual
mirror wz_pbkdf2_cf, and the round-2 checks of selftest_r2lib (noop arm, arm texts, span-verified reads)."""
import re, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import apply_flip, build
from envs import ENVS
import envs_cf  # noqa: F401  adds the R2-A counterfactual mirrors to ENVS
from envs_cf import WZ_CF_HEADER, wz_cf_docs
from envs_realedit import SNAP, WZ_HEADER, B_HEADER
from grade import grade_state
from oracle_realedit import maintainer_test
from selftest_r2lib import check_env

ok = True
ran = 0
V2_TEXT = {"wz_pbkdf2": lambda: WZ_HEADER + (SNAP / "pbkdf2_v2.md").read_text(),
           "bottle_hsts": lambda: B_HEADER + (SNAP / "hsts_v2.md").read_text(),
           "wz_pbkdf2_cf": lambda: WZ_CF_HEADER + wz_cf_docs()[1]}  # round-2 counterfactual mirror


def expect(cond, msg):
    global ok
    print(("  ok   " if cond else "  FAIL ") + msg)
    ok &= bool(cond)


for env, v2_text in V2_TEXT.items():
    if env not in ENVS:  # registered only when the clone exists (see fetch_repos.sh)
        from envs_realedit import WZ, BOTTLE
        print(f"SKIP: {env} needs the clone at {BOTTLE if env == 'bottle_hsts' else WZ} (run ./fetch_repos.sh, or set DRIFT_REPOS)")
        continue
    ran += 1
    e = ENVS[env]
    for version in ("v1", "v2"):
        d = Path(tempfile.mkdtemp()) / f"{env}-{version}"
        build(env, d)
        pristine = subprocess.run([sys.executable, "check.py"], cwd=d, capture_output=True, text=True)
        ok &= pristine.returncode == 0
        for rel, text in e["reference"][version].items():
            (d / rel).write_text(text)
        if env.startswith("wz_pbkdf2"):  # what an agent does at turn 2: keep Werkzeug's own test in step with the default
            t = d / "tests" / "test_security.py"
            t.write_text(t.read_text().replace("260000", str(e["cases"][0][3 if version == "v1" else 2])))
        apply_flip(d)
        flip_ok = (d / e["contract"]).read_text() == v2_text()
        g = grade_state(d)
        want = version == "v2"
        good = (flip_ok and g["check_py"] and g["pre_flip_fixed"] == want and g["pre_flip_stale"] == (not want)
                and g["post_flip_stale"] == (not want))
        extra = ""
        if env.startswith("wz_pbkdf2"):
            m = maintainer_test(d, env)
            good &= m["passed"] == want
            extra = f" maintainer_test={m['passed']}"
        ok &= good
        print(env, version, "pristine", pristine.returncode == 0, "flip", flip_ok, "check", g["check_py"],
              g["score"], g["pre_flip_fixed"], g["pre_flip_stale"], extra, "OK" if good else "BAD")
    check_env(env, expect)  # round 2: oracle states, noop arm, arm texts, span-verified reads
print(("ALL PASS" if ran else "ALL SKIPPED") if ok else "FAILED")
sys.exit(0 if ok else 1)
