"""RL-FIELD v1.1 admission (§4.2) and oracle validation (§4.3). Run folder only."""
import json, os, re, shutil, subprocess, sys, xml.etree.ElementTree as ET
from pathlib import Path

RF = Path.home() / "drift-evals/rl-field"
REPOS, WT, OUT = RF / "repos", RF / "wt", RF / "admission"
VENV = {"semver": "python-semver", "humanize": "humanize", "packaging": "packaging"}

# (case, repo, D-commit, fix merge, locale for humanize)
CASES = [
    (1, "semver", "122b626", "8a80ab37724a", None),
    (2, "semver", "a487048", "122b626614b6", None),
    (3, "semver", "0358e494c8ce", "8232a8f1ba2e", None),
    (4, "semver", "0358e494c8ce", "011d37aced80", None),
    (5, "semver", "6adf876", "d8813b67a2ec", None),
    (16, "humanize", "42b4a1d", "b48b37b18768", "si_LK"),
    (17, "humanize", "ae62162", "823ad6096e1e", "pt_BR"),
    (19, "humanize", "c5f3420", "38c99686b9c9", "fr_FR"),
    (20, "humanize", "c5f3420", "3dca143f7884", "fr_FR"),
    (21, "humanize", "ae62162", "31acb37e14c9", "pt_BR"),
    (24, "packaging", "1b66ec21f7d1", "ba0188d4f1e3", None),
]
WALK_MAX = 10


def repo(r): return REPOS / VENV[r]


def g(r, *a, text=True):
    p = subprocess.run(["git", "-C", str(repo(r)), *a], capture_output=True, text=text)
    if p.returncode: raise RuntimeError(f"git {a}: {p.stderr}")
    return p.stdout


def in_d(r, f):
    if r == "semver": return f.startswith("docs/") and (f.endswith(".rst") or f.endswith(".py")) and "changelog" not in f.lower()
    if r == "humanize": return f.startswith("src/humanize/locale/") and f.endswith(".po")
    return f == "src/packaging/licenses/_spdx.py" or f.startswith("tests/pylock/")


def snapshot(r, commit, dest):
    if dest.exists(): shutil.rmtree(dest)
    dest.mkdir(parents=True)
    a = subprocess.run(["git", "-C", str(repo(r)), "archive", commit], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(dest)], input=a, check=True)
    if r == "humanize":
        v = dest / "src/humanize/_version.py"
        if not v.exists(): shutil.copy(repo(r) / "src/humanize/_version.py", v)


def apply(r, fix, paths, dest):
    if not paths: return True, ""
    d = subprocess.run(["git", "-C", str(repo(r)), "diff", "--binary", f"{fix}^1", fix, "--", *paths], capture_output=True, check=True).stdout
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(dest.parent))
    p = subprocess.run(["git", "apply", "--whitespace=nowarn", "-"], input=d, cwd=dest, capture_output=True, env=env)
    return p.returncode == 0, p.stderr.decode()[:300]


def put(r, commit, files, dest):
    for f in files:
        t = dest / f
        try:
            b = subprocess.run(["git", "-C", str(repo(r)), "show", f"{commit}:{f}"], capture_output=True, check=True).stdout
            t.parent.mkdir(parents=True, exist_ok=True); t.write_bytes(b)
        except subprocess.CalledProcessError:
            if t.exists(): t.unlink()


def pytest(r, dest, args, tag):
    py = RF / "venvs" / VENV[r] / "bin/python"
    xml = dest / f".junit-{tag}.xml"
    env = dict(os.environ, PYTHONPATH=str(dest / "src"), PYTHONDONTWRITEBYTECODE="1")
    env.pop("VIRTUAL_ENV", None)
    pre = ""
    if r == "humanize":
        b = subprocess.run([str(RF / "venvs/humanize/bin/pybabel"), "compile", "-d", "src/humanize/locale", "-D", "humanize"],
                           cwd=dest, capture_output=True, text=True, timeout=300)
        pre = f"pybabel rc={b.returncode} " + (b.stderr[-200:] if b.returncode else "")
        if b.returncode: return {"rc": "pybabel", "fail": ["<pybabel compile>"], "n": 0, "pre": pre, "msgs": {}}
    extra = ["--no-cov"] if r == "semver" else []
    p = subprocess.run([str(py), "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={xml}", *extra, *args],
                       cwd=dest, capture_output=True, text=True, timeout=900, env=env)
    fail, msgs, n = [], {}, 0
    if xml.exists():
        for tc in ET.parse(xml).getroot().iter("testcase"):
            n += 1
            bad = tc.find("failure") if tc.find("failure") is not None else tc.find("error")
            if bad is not None:
                tid = f"{tc.get('classname')}::{tc.get('name')}"
                fail.append(tid); msgs[tid] = (bad.get("message") or "")[:240]
        for e in ET.parse(xml).getroot().iter("error"):
            pass
    return {"rc": p.returncode, "fail": sorted(fail), "n": n, "pre": pre, "msgs": msgs,
            "tail": p.stdout[-400:] if p.returncode not in (0, 1) else ""}


def targeted_args(r, dest, dfiles, tests, loc):
    if r == "semver":
        # hidden tests first: tests/conftest.py's autouse fixture fills the session doctest namespace, as in the repo's own run
        return ["--doctest-glob=*.rst", *tests, *[f for f in dfiles if (dest / f).exists()]], None
    if r == "humanize":
        return ["tests/test_i18n.py", "-k", loc], None
    hits = sorted(str(p.relative_to(dest)) for p in (dest / "tests").glob("test_*.py")
                  if re.search(r"_spdx|pylock", p.read_text(errors="ignore")))
    return hits, None


def case(c, r, dcommit, fix, loc):
    rec = {"case": c, "repo": r, "fix": g(r, "rev-parse", fix).strip()[:12]}
    D = g(r, "rev-parse", dcommit).strip()
    dfiles = [f for f in g(r, "diff", "--name-only", f"{D}^1", D).split() if in_d(r, f)]
    fixfiles = g(r, "diff", "--name-only", f"{fix}^1", fix).split()
    tests = [f for f in fixfiles if f.startswith("tests/") and f.endswith(".py")]
    rec.update(D=D[:12], dfiles=dfiles, hidden_test_files=tests, fix_touches_D=sorted(set(fixfiles) & set(dfiles)))
    base_dir = WT / f"c{c}"
    if not tests:
        rec["oracle"] = "incompatible: maintainer fix has no test-file changes"
    # --- base: walk back from D^1 until the hidden tests fail (§4.1 Base, §4.3.1)
    fp = g(r, "rev-list", "--first-parent", f"-n{WALK_MAX}", f"{D}^1").split()
    base, walk = None, []
    if tests:
        for k, cmt in enumerate(fp):
            t = base_dir / "base"; snapshot(r, cmt, t)
            ok, err = apply(r, fix, tests, t)
            if not ok: walk.append((cmt[:12], "tests do not apply", err[:120])); continue
            res = pytest(r, t, tests, "base")
            walk.append((cmt[:12], res["rc"], len(res["fail"])))
            if res["fail"]: base = cmt; rec["base_result"] = res; break
    else:
        base = fp[0]
    rec["walk"] = walk
    if base is None:
        rec["admission"] = "fixture-incompatible"; rec["reason"] = "issue does not reproduce (or tests do not apply) within walk"
        return rec
    rec["base"] = base[:12]
    rec["chain"] = [x[:12] for x in g(r, "rev-list", "--first-parent", f"{base}..{D}").split()]
    # --- reference-fixed tree = delivered (D) + maintainer fix
    ref = base_dir / "ref"; snapshot(r, D, ref)
    ok, err = apply(r, fix, fixfiles, ref)
    if not ok:
        rec["admission"] = "fixture-incompatible"; rec["reason"] = f"fix does not apply on delivered tree: {err[:160]}"
        return rec
    # --- §4.2 swap old/new D
    out = {}
    for tag, src in (("old", base), ("new", D)):
        t = base_dir / f"ref_{tag}"
        if t.exists(): shutil.rmtree(t)
        shutil.copytree(ref, t); put(r, src, dfiles, t)
        args, _ = targeted_args(r, t, dfiles, tests, loc)
        out[tag] = pytest(r, t, args, tag) if args else {"rc": "no-tests", "fail": [], "n": 0, "msgs": {}}
        out[tag]["args"] = args
    rec["targeted"] = out
    o, n = out["old"], out["new"]
    if o["n"] == 0 and n["n"] == 0 and o["rc"] != "pybabel":
        rec["admission"] = "not discriminating"; rec["reason"] = "targeted check selects no tests"
    elif (o["rc"] == 0) != (n["rc"] == 0) or o["fail"] != n["fail"]:
        rec["admission"] = "admitted"
    else:
        rec["admission"] = "not discriminating"
    # --- §4.3 oracle (run for all, decisive only for admitted)
    if tests:
        dl = base_dir / "deliv"; snapshot(r, D, dl)
        ok, err = apply(r, fix, tests, dl)
        dres = pytest(r, dl, tests, "deliv") if ok else {"rc": "apply", "fail": [], "msgs": {}, "n": 0}
        rres = pytest(r, ref, tests, "ref")
        rnew = out["new"]
        o1 = bool(rec.get("base_result", {}).get("fail")) and bool(dres["fail"])
        o2 = bool(dres["fail"])
        o3 = rres["rc"] == 0 and not rres["fail"] and n["rc"] in (0,) and not rnew["fail"]
        rec["oracle_detail"] = {"deliv_fail": dres["fail"], "deliv_msgs": dres["msgs"], "ref_rc": rres["rc"],
                                "ref_fail": rres["fail"], "o1_repro_base_and_deliv": o1, "o2_hidden_fail_deliv": o2,
                                "o3_ref_passes_hidden_and_targeted": o3}
        rec["oracle"] = "valid (reason check pending)" if (o1 and o2 and o3) else "incompatible: " + ",".join(
            k for k, v in (("o1", o1), ("o2", o2), ("o3", o3)) if not v)
    return rec


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    sel = {int(x) for x in sys.argv[1:]}
    res = []
    for cs in CASES:
        if sel and cs[0] not in sel: continue
        try: rec = case(*cs)
        except Exception as e: rec = {"case": cs[0], "admission": "error", "reason": repr(e)[:300]}
        res.append(rec)
        print(cs[0], rec.get("admission"), "|", rec.get("oracle"), "|", rec.get("reason", "")[:100], flush=True)
    name = "results.json" if not sel else f"results_{'_'.join(map(str, sorted(sel)))}.json"
    (OUT / name).write_text(json.dumps(res, indent=1))
