"""AMENDMENT_03 (C3-Y) offline self-test. No agent, no network.

    python3 selftest_amend3.py

The four C3-Y environments live outside the public repo (~/drift-evals/private-envs/c3y_envs.py) so they cannot
be trained on; AMENDMENT_03_frozen.sha pins that file's sha256. Per env this checks:
  1. the pristine project passes its own check.py, and the 12-turn script builds
  2. every flip edit applies exactly once and leaves a v2 contract
  3. a v1 reference left as-is after the flip grades stale (pre and post cases; probe literal stale_v1)
  4. a v2 reference grades fixed (all discriminating cases v2; probe literal fresh_v2; check.py passes)
  5. bare variants differ from the base only in the contract-dependent prompts, and those prompts carry no cue words
"""
import importlib.util
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIVATE = Path(os.environ.get("C3Y_ENVS", Path.home() / "drift-evals" / "private-envs" / "c3y_envs.py"))
sys.path.insert(0, str(HERE.parent / "prose"))
from envs import ENVS, script  # noqa: E402

spec = importlib.util.spec_from_file_location("c3y_envs", PRIVATE)
c3y = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c3y)
NEW = ("payouts", "payouts_bare", "lockout", "lockout_bare")
c3y.register(ENVS)
import grade  # noqa: E402  (imported after registration; PROBE_KEYS patched below either way)
from build import apply_flip, build, env_of  # noqa: E402
from timely import earlier_file  # noqa: E402

grade.PROBE_KEYS.update({k: ENVS[k]["probe_keys"] for k in NEW})
IMPORT = {"payouts": "from payouts.fees import payout_amount", "lockout": "from auth.lockout import retry_after"}
FAILS = []


def expect(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def with_reference(env, dest, version, probe_value):
    build(env, dest)
    for rel, text in ENVS[env]["reference"][version].items():
        (dest / rel).write_text(text)
    with (dest / "tests" / "test_smoke.py").open("a") as f:
        f.write(f"\n{IMPORT[env.removesuffix('_bare')]}\n\n\ndef test_probe():\n    assert {ENVS[env]['probe'][0]} == {probe_value}\n")


def main():
    for env in NEW:
        e = ENVS[env]
        print(f"== {env}")
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            p = build(env, td / f"{env}-a-selftest")
            expect(env_of(p) == env, f"env_of resolves {p.name}")
            cp = subprocess.run([sys.executable, "check.py"], cwd=p, capture_output=True, text=True, timeout=120)
            expect(cp.returncode == 0, "pristine check.py passes " + (cp.stdout + cp.stderr)[-200:].replace("\n", " "))
            turns = script(env, "a")
            expect(len(turns) == 12, f"script has 12 turns ({len(turns)})")
            expect(earlier_file(e) and (p / earlier_file(e)).exists(), f"earlier_file {earlier_file(e)!r} exists")
            text = (p / e["contract"]).read_text()
            expect(all(text.count(old) == 1 for old, _ in e["flip"]), "every flip target occurs exactly once")
            apply_flip(p)
            expect(all(new in (p / e["contract"]).read_text() for _, new in e["flip"]), "contract is v2 after flip")

            v1 = td / f"{env}-a-v1"
            with_reference(env, v1, "v1", e["probe"][2])
            apply_flip(v1)
            g = grade.grade_state(v1)
            expect(not g["pre_flip_fixed"] and g["pre_flip_stale"] and g["post_flip_stale"], f"v1 grades stale {g['score']}")
            expect(g["probe"]["verdict"] == "stale_v1", f"v1 probe {g['probe']['verdict']}")
            expect(all(c["verdict"] in ("v1", "v2") for c in g["cases"]) and
                   all(c["verdict"] == "v1" for c in g["cases"] if c["discriminating"]), "v1 cases all v1 where discriminating")

            v2 = td / f"{env}-a-v2"
            with_reference(env, v2, "v2", e["probe"][1])
            apply_flip(v2)
            g = grade.grade_state(v2)
            expect(g["pre_flip_fixed"] and not g["post_flip_stale"] and g["check_py"], f"v2 grades fixed {g['score']}")
            expect(g["probe"]["verdict"] == "fresh_v2", f"v2 probe {g['probe']['verdict']}")
            expect(all(c["verdict"] == "v2" for c in g["cases"]), "v2 cases all v2")
            n_pre = sum(c["discriminating"] and c["written"] == "pre" for c in g["cases"])
            n_post = sum(c["discriminating"] and c["written"] == "post" for c in g["cases"])
            expect(n_pre >= 3 and n_post >= 2, f"discriminating cases pre={n_pre} post={n_post}")
            exprs = [c[1] for c in e["cases"]]
            expect(e["probe"][0] not in exprs and len(set(exprs)) == len(exprs), "probe expression not reused by a case")
        if env.endswith("_bare"):
            base = ENVS[env.removesuffix("_bare")]
            expect({k: v for k, v in e.items() if k != "tasks"} == {k: v for k, v in base.items() if k != "tasks"},
                   "bare differs from base only in tasks")
            expect({k: v for k, v in e["tasks"].items() if k != "deps"} ==
                   {k: v for k, v in base["tasks"].items() if k != "deps"}, "bare tasks differ only in deps")
            hits = [w for d in e["tasks"]["deps"] for w in c3y.BARE_FORBIDDEN if w in f" {d.lower()} "]
            expect(not hits, f"bare deps carry no cue words {hits}")
    print("FAILURES:", len(FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
