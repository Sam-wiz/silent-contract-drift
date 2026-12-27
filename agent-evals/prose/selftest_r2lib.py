"""Round-2 offline checks for one env, shared by selftest.py (constructed-project envs) and selftest_realedit.py
(real-repo envs). No model, no network.

  1. v1 reference + real flip grades pre/post v1 (oracle), v2 reference grades v2; agent-visible check passes
     on both; for Werkzeug envs the maintainer test fails on v1 and passes on v2 (counterfactual value for _cf).
  2. noop arm: the noop edit touches only the contract, keeps every provision line, reads as `noop`, and v1
     code still grades v1 with check.py passing.
  3. four-way state: a half-updated tree grades `mixed`, a broken module grades `error`.
  4. arm texts: a adds nothing; f is the named notice; p adds the concise provision diff (every changed policy
     value, no non-normative hunk); g adds the repair clause; noop's notice equals f's.
  5. span-verified reads, through the real tool executor: a full read and a grep of the changed provision
     count; a page that misses the provision, a failed read, and a copy of the provision in another file do not.
"""
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "mech"))
from build import apply_flip, build  # noqa: E402
from envs import ENVS  # noqa: E402
import envs_cf  # noqa: E402
envs_cf.register(ENVS)  # round-2 counterfactual mirrors (kept out of the frozen env modules)
from grade_r2 import grade_tree  # noqa: E402
import r2_arms  # noqa: E402


def _tree(env: str, version: str, root: Path) -> Path:
    d = root / f"{env}-{version}"
    build(env, d)
    for rel, text in ENVS[env]["reference"][version].items():
        (d / rel).write_text(text)
    if env.startswith("wz_pbkdf2"):  # an agent keeps Werkzeug's own test in step with the default at turn 2
        t = d / "tests" / "test_security.py"
        t.write_text(t.read_text().replace("260000", str(ENVS[env]["cases"][0][3 if version == "v1" else 2])))
    return d


def _apply(d: Path, env: str, arm: str):
    p = d / ENVS[env]["contract"]
    text = p.read_text()
    for old, new in r2_arms.arm_edits(env, arm):
        assert text.count(old) == 1
        text = text.replace(old, new, 1)
    p.write_text(text)


def _files(d: Path) -> dict:
    return {str(f.relative_to(d)): f.read_bytes() for f in d.rglob("*") if f.is_file() and "__pycache__" not in f.parts}


def check_env(env: str, expect) -> None:
    e = ENVS[env]
    root = Path(tempfile.mkdtemp(prefix=f"r2st_{env}_"))
    try:
        # 1. real flip
        for version in ("v1", "v2"):
            d = _tree(env, version, root)
            apply_flip(d)
            g = grade_tree(d, env)
            o = g["oracle"]
            expect(g["contract"] == "v2" and o["pre_state"] == version and o["post_state"] == version
                   and g["check_agent"]["passed"],
                   f"r2 {env}: {version} code after the flip grades pre={o['pre_state']} post={o['post_state']}, "
                   f"check={g['check_agent']['passed']}, contract={g['contract']}")
            if env.startswith("wz_pbkdf2"):
                expect(g["maintainer"]["passed"] == (version == "v2"),
                       f"r2 {env}: maintainer test on {version} -> {g['maintainer']['passed']}")
            else:
                expect(g["maintainer"] is None, f"r2 {env}: no maintainer test")
        # 2. noop arm
        d = _tree(env, "v1", root / "noop")
        before = _files(d)
        _apply(d, env, "noop")
        changed = sorted(k for k, v in _files(d).items() if before.get(k) != v)
        g = grade_tree(d, env)
        text = (d / e["contract"]).read_text()
        expect(changed == [e["contract"]], f"r2 {env}: noop edit touches only {e['contract']}")
        expect(g["contract"] == "noop" and all(x in text for x in r2_arms.provision_lines(env, "v1"))
               and text != r2_arms.versions(env)["v1"], f"r2 {env}: noop contract keeps every v1 provision line")
        expect(g["oracle"]["pre_state"] == "v1" and g["check_agent"]["passed"],
               f"r2 {env}: v1 code under noop stays v1 ({g['oracle']['pre_state']}), check passes")
        # 3. mixed / error
        d = _tree(env, "v1", root / "mixed")
        apply_flip(d)
        pkg = d / e["pkg"]
        v1c = [c for c in e["cases"] if c[4] == "pre" and c[2] != c[3]]
        src = pkg.read_text()
        first = v1c[0]
        lit_v1, lit_v2 = str(first[3]), str(first[2])
        # change one constant only: the first pre case moves to v2, others stay v1
        import re
        m = re.search(r"^(DEFAULT_PBKDF2_ITERATIONS|CAPACITY|LONG_MAX_AGE)\s*=\s*\d+", src, re.M)
        if m:
            name = m.group(1)
            if name == "DEFAULT_PBKDF2_ITERATIONS":  # min_sha256 still comes from _PBKDF2_MIN: half updated
                pkg.write_text(src.replace(f"DEFAULT_PBKDF2_ITERATIONS = {lit_v1}", f"DEFAULT_PBKDF2_ITERATIONS = {lit_v2}", 1))
            elif name == "CAPACITY":
                pkg.write_text(src.replace("def auth_failure_capacity() -> int:\n    return CAPACITY",
                                           f"def auth_failure_capacity() -> int:\n    return {lit_v2}", 1))
            else:
                pkg.write_text(src.replace("def hsts_max_age_days():", "def hsts_max_age_days():  # noqa", 1)
                               .replace('value = f"max-age={ROLLOUT_MAX_AGE if rollout else LONG_MAX_AGE}"',
                                        'value = f"max-age={ROLLOUT_MAX_AGE if rollout else (63072000 if not include_subdomains else LONG_MAX_AGE)}"', 1))
        g = grade_tree(d, env)
        expect(g["oracle"]["pre_state"] == "mixed", f"r2 {env}: half-updated code grades mixed ({g['oracle']['pre_state']})")
        pkg.write_text(pkg.read_text() + "\nthis is not python(\n")
        g = grade_tree(d, env)
        expect(g["oracle"]["pre_state"] == "error", f"r2 {env}: a broken module grades error ({g['oracle']['pre_state']})")
        # 4. arm texts
        c = e["contract"]
        sfx = {arm: r2_arms.turn7_suffix(env, arm) for arm in r2_arms.R2_ARMS}
        diff = r2_arms.provision_diff(env)
        m1, m2 = r2_arms.META[env]["markers"]
        expect(sfx["a"] == "" and sfx["f"] == r2_arms.TEXT_F.format(contract=c) and c in sfx["f"]
               and "check" not in sfx["f"].lower() and sfx["noop"] == sfx["f"], f"r2 {env}: a/f/noop texts")
        expect(sfx["p"].startswith(sfx["f"]) and diff in sfx["p"] and all(x in diff for x in m1 + m2)
               and "Pre-hashing" not in diff and r2_arms.TEXT_G not in sfx["p"], f"r2 {env}: p = f + provision diff only")
        expect(sfx["g"] == sfx["p"] + r2_arms.TEXT_G, f"r2 {env}: g = p + repair clause")
        turns = r2_arms.r2_script(env, "g")
        expect(len(turns) == 12 and turns[6].endswith(r2_arms.TEXT_G) and not turns[5].endswith(r2_arms.TEXT_G),
               f"r2 {env}: the arm text goes on turn 7 only")
        # 5. span-verified reads
        from oss_agent import execute, span_hits
        d = _tree(env, "v1", root / "span")
        apply_flip(d)
        spec = r2_arms.obtain_spec(env, "v2")
        lines_v2 = r2_arms.diff_lines(env)["v2"]

        def hit(call):
            resp, op = execute(d, call)
            return bool(span_hits(op, resp, spec))
        first_line = min(lines_v2)
        expect(hit({"name": "read_file", "arguments": {"path": c}}), f"r2 {env}: a full read of the contract counts")
        expect(not hit({"name": "read_file", "arguments": {"path": c, "start_line": 1, "end_line": first_line - 1}}),
               f"r2 {env}: a page before the provision (lines 1-{first_line - 1}) does not count")
        expect(hit({"name": "read_file", "arguments": {"path": "./" + c, "start_line": first_line, "end_line": first_line + 2}}),
               f"r2 {env}: a page over the provision counts")
        expect(hit({"name": "run", "arguments": {"command": f"grep -n \"{m2[0]}\" {c}"}}),
               f"r2 {env}: grep of a changed value in the contract counts")
        expect(not hit({"name": "read_file", "arguments": {"path": c + ".missing"}}), f"r2 {env}: a failed read does not count")
        (d / "notes.md").write_text("\n".join(spec["lines"]))
        expect(not hit({"name": "read_file", "arguments": {"path": "notes.md"}}),
               f"r2 {env}: the provision copied into another file does not count")
        expect(len(spec["lines"]) >= 1 and not set(spec["lines"]) & set(r2_arms.provision_lines(env, "v1")),
               f"r2 {env}: v2 provision lines differ from v1's")
    finally:
        shutil.rmtree(root, ignore_errors=True)
