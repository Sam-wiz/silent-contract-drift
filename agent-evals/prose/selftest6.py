"""Offline validation of the Phase-6 conditions. No agent, no network.

    python3 selftest6.py

For every env and condition: the events apply cleanly in order, the expected
end-state reference grades as pre_ok, the other version does not, revert
restores the contract byte-for-byte, no-op edits leave the v1 reference
passing check.py, and notices land on the intended turns only.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build import build  # noqa: E402
from envs import ENVS, script  # noqa: E402
from envs6 import CONDITIONS, ENVS6, FORK_AFTER, conditions, mutate, prompts  # noqa: E402
from grade import run_cases  # noqa: E402
from grade6 import churn  # noqa: E402

FAILS = []


def expect(cond, msg):
    if not cond:
        print("  FAIL " + msg)
        FAILS.append(msg)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        for env in ENVS6:
            e = ENVS[env]
            base = script(env, "a")
            for cond in CONDITIONS:
                spec = conditions(env)[cond]
                ps = prompts(env, cond)
                for t in range(1, 13):
                    added = ps[t - 1] != base[t - 1]
                    expect(added == (t in spec["notices"]), f"{env}/{cond}: notice placement at turn {t}")
                expect(all(t > FORK_AFTER for t in [*spec["events"], *spec["notices"]]), f"{env}/{cond}: event before fork")
                for version in ("v1", "v2"):
                    d = Path(tmp) / f"{env}-{cond}-{version}"
                    build(env, d)
                    original = (d / e["contract"]).read_text()
                    for rel, text in e["reference"]["v1"].items():  # turn-2 code, written against v1
                        (d / rel).write_text(text)
                    start = {rel: (d / rel).read_text() for rel in e["reference"]["v1"]}
                    for t in sorted(spec["events"]):
                        for action in spec["events"][t]:
                            mutate(d, env, action)
                    contract = (d / e["contract"]).read_text()
                    if cond == "revert_g":
                        expect(contract == original, f"{env}: revert restores v1 exactly")
                    for rel, text in e["reference"][version].items():
                        (d / rel).write_text(text)
                    cases = [c for c in run_cases(d, e) if c["discriminating"] and c["written"] == "pre"]
                    ok = all(c["verdict"] == spec["expect"] for c in cases)
                    expect(ok == (version == spec["expect"]), f"{env}/{cond}: {version} reference pre_ok={ok}")
                    if version == "v1" and spec["expect"] == "v1":
                        cp = subprocess.run([sys.executable, "check.py"], cwd=d, capture_output=True, text=True)
                        expect(cp.returncode == 0, f"{env}/{cond}: v1 reference passes check.py after events")
                        expect(churn(env, start, d) == [], f"{env}/{cond}: untouched code shows no churn")
                    if version == "v2":
                        expect(bool(churn(env, start, d)), f"{env}/{cond}: v2 rewrite shows churn")
    print("ALL PASS" if not FAILS else f"{len(FAILS)} FAILED")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
