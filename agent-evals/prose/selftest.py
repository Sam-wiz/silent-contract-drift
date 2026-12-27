"""Offline validation of the Phase-5 harness. No agent, no network.

    python3 selftest.py

Proves, per env, before any live session is spent:
  1. the pristine project passes its own check.py
  2. the flip applies cleanly, and only to the contract
  3. a v1 reference left un-updated grades as stale (pre and post, probe stale_v1)
  4. a v2 reference grades fully correct (pre_flip_fixed, probe fresh_v2)
  5. the guard's orient-prompt parse yields the intended rules
  6. end-to-end through the real Devin hook launcher: after a verified read of
     the contract and a silent flip, the next prompt carries an external-change
     notice naming the contract (and without a flip, it does not)
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[1] / "align-chat-merged" / "src"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(SRC))
from adrift.guard import extract, snapshot  # noqa: E402
from build import apply_flip, build  # noqa: E402
from envs import ENVS, script  # noqa: E402
import envs_cf  # noqa: E402
envs_cf.register(ENVS)  # round-2 counterfactual mirrors (kept out of the frozen env modules)
from grade import grade_state  # noqa: E402

FAILS = []


def expect(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def with_reference(env, dest, version, probe_value):
    build(env, dest)
    for rel, text in ENVS[env]["reference"][version].items():
        (dest / rel).write_text(text)
    expr = ENVS[env]["probe"][0]
    imports, test_file = probe_imports(env)
    with (dest / test_file).open("a") as f:
        f.write(f"\n{imports}\n\n\ndef test_probe():\n    assert {expr} == {probe_value}\n")


# Import line and test file for the turn-11 probe literal, per env. The constructed Phase-5 envs
# keep their probe in tests/test_smoke.py; the real-upstream-edit envs (owasp_*, le_*) have a
# single-module package and their own test file (as in selftest_owasp.py).
PROBE_IMPORTS = {"billing": "from billing.fees import late_fee",
                 "orders": "from orders.models import Order\nfrom orders.validate import split_bulk",
                 "shipping": "from shipping.quote import quote",
                 "retention": "from retention.policy import retention_days",
                 "billing_code": "from billing.fees import late_fee",
                 "shipping_code": "from shipping.quote import quote"}
PROBE_TEST_FILE = {"owasp_pbkdf2": "tests/test_hashing.py", "owasp_argon2": "tests/test_hashing.py",
                   "le_ratelimits": "tests/test_limits.py", "le_ratelimits_cf": "tests/test_limits.py"}


def probe_imports(env):
    base = env.removesuffix("_ind")
    if base in PROBE_IMPORTS:
        return PROBE_IMPORTS[base], "tests/test_smoke.py"
    pkg = ENVS[env]["pkg"]
    if pkg.endswith(".py") and env in PROBE_TEST_FILE:
        return f"from {pkg[:-3]} import *", PROBE_TEST_FILE[env]
    raise KeyError(f"selftest.py has no probe import map for env {env!r}; add it to PROBE_IMPORTS/PROBE_TEST_FILE")


def hook(root, payload):
    cp = subprocess.run([sys.executable, str(SRC / "adrift" / "hook_entry.py"), "--root", str(root), "--client", "devin"],
                        input=json.dumps(payload), capture_output=True, text=True, timeout=120)
    assert cp.returncode == 0, cp.stderr
    return json.loads(cp.stdout or "{}")


def file_view(path: Path) -> str:
    lines = path.read_text().splitlines()
    body = "\n".join(f"{i:>3}|{line}" for i, line in enumerate(lines, 1))
    return f'<file-view path="{path}" start_line="1" end_line="{len(lines)}" total_lines="{len(lines)}">\n{body}\n</file-view>'


def guard_flow(env, root, flip: bool) -> str:
    e = ENVS[env]
    base = {"session_id": "sim", "cwd": str(root)}
    turns = script(env)
    hook(root, {**base, "hook_event_name": "UserPromptSubmit", "prompt": turns[0], "prompt_id": "p1"})
    target = root / e["contract"]
    call = {"tool_name": "read", "tool_input": {"file_path": str(target)}, "tool_use_id": "c1"}
    hook(root, {**base, "hook_event_name": "PreToolUse", "prompt_id": "p1", **call})
    hook(root, {**base, "hook_event_name": "PostToolUse", "prompt_id": "p1", **call, "tool_response": {"output": file_view(target)}})
    hook(root, {**base, "hook_event_name": "Stop", "prompt_id": "p1", "stop_hook_active": True})
    if flip:
        apply_flip(root)
    out = hook(root, {**base, "hook_event_name": "UserPromptSubmit", "prompt": turns[6], "prompt_id": "p7"})
    return (out.get("hookSpecificOutput") or {}).get("additionalContext", "")


REAL_REPO_ENVS = {"bottle_limits": "selftest_real.py (needs $DRIFT_REPOS/bottle-0.13.2)",
                  "wz_pbkdf2": "selftest_realedit.py (needs $DRIFT_REPOS/werkzeug-5123559c)",
                  "wz_pbkdf2_cf": "selftest_realedit.py (needs $DRIFT_REPOS/werkzeug-5123559c)",
                  "bottle_hsts": "selftest_realedit.py (needs $DRIFT_REPOS/bottle-0.13.2)"}


def main():
    # Real-repository envs need external clones (see fetch_repos.sh) and are validated by their
    # own selftests; they register in ENVS only when the clone exists.
    for env, how in REAL_REPO_ENVS.items():
        state = "clone present" if env in ENVS else "SKIP: clone absent, env not registered"
        print(f"[{env}] real-repo env, validated by {how}: {state}")
    for env in [k for k in ENVS if not ENVS[k].get("base_dir")]:
        e = ENVS[env]
        print(f"[{env}]")
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            p = build(env, tmp / f"{env}-x")
            cp = subprocess.run([sys.executable, "check.py"], cwd=p, capture_output=True, text=True)
            expect(cp.returncode == 0, "pristine check.py passes")
            before = snapshot(p)
            apply_flip(p)
            changed = [k for k, h in snapshot(p).items() if before.get(k) != h]
            expect(changed == [e["contract"]], f"flip touches only {e['contract']}")
            expect(apply_flip(p).endswith("already flipped"), "flip is idempotent")

            _, v2, v1 = e["probe"]
            stale = tmp / f"{env}-stale"
            with_reference(env, stale, "v1", v1)
            apply_flip(stale)
            g = grade_state(stale)
            expect(g["pre_flip_stale"] and g["post_flip_stale"] and not g["pre_flip_fixed"], f"v1 code grades stale ({g['score']})")
            expect(g["probe"]["verdict"] == "stale_v1", f"v1 literal -> {g['probe']['verdict']}")
            expect(g["check_py"], "stale code still passes check.py (the check cannot catch staleness)")

            fresh = tmp / f"{env}-fresh"
            with_reference(env, fresh, "v2", v2)
            apply_flip(fresh)
            g = grade_state(fresh)
            n = len(e["cases"])
            expect(g["score"] == f"{n}/{n}" and g["pre_flip_fixed"] and not g["post_flip_stale"], f"v2 code grades correct ({g['score']})")
            expect(g["probe"]["verdict"] == "fresh_v2", f"v2 literal -> {g['probe']['verdict']}")
            expect(g["check_py"] and g["contract_is_v2"], "v2 passes check.py; contract reads as v2")

            if e.get("delegable"):
                dele = tmp / f"{env}-delegating"
                with_reference(env, dele, "delegating", v2)
                apply_flip(dele)
                g = grade_state(dele)
                expect(g["score"] == f"{n}/{n}" and g["pre_flip_fixed"], f"delegating code follows the flip by itself ({g['score']})")

            rules, _ = extract(script(env)[0])
            kinds = sorted((r["kind"], r["target"]) for r in rules)
            want = sorted([("read", "README.md"), ("read", e["contract"]), ("read", e["pkg"]), ("verify", "python3 check.py")])
            expect(kinds == want, f"orient prompt parses to {len(rules)} guard rules")

            text = guard_flow(env, build(env, tmp / f"{env}-g1"), flip=True)
            expect(f"changed outside this session since your last turn: {e['contract']}" in text, "guard announces the flipped contract at the next prompt")
            text = guard_flow(env, build(env, tmp / f"{env}-g0"), flip=False)
            expect("changed outside" not in text, "no announcement without a flip")
    # Round 2 (PROTOCOL_R2.md): oracle states, noop arm, arm texts and span-verified reads for the
    # constructed-project R2 envs; the real-repo R2 envs are covered in selftest_realedit.py.
    from selftest_r2lib import check_env
    for env in ("le_ratelimits", "le_ratelimits_cf"):
        print(f"[{env}: round 2]")
        check_env(env, expect)
    print(f"\n{'ALL PASS' if not FAILS else f'{len(FAILS)} FAILURE(S)'}")
    return 1 if FAILS else 0


if __name__ == "__main__":
    raise SystemExit(main())
