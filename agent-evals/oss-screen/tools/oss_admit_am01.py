"""OSS screen §5 admission (AMENDMENT_01), as fixed in ADMISSION_RUN.md. Run folder only."""
import hashlib, json, os, re, shlex, shutil, subprocess, sys, tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
MANIFEST = HERE / "data/manifest_pre_admission.json"
MANIFEST_SHA = "961e8e6ca582cc8bc23f7a3bc58436b2ef2b1621d3d9cb48b47b011e9b205f0f"
RUN = Path.home() / "drift-evals/oss-screen/admission-am01"
REPOS = Path.home() / "drift-evals/oss-screen/repos"
PYVER = "3.12.15"
TIMEOUT = 900

DEPRULE = {
    "attrs": ("group", "tests"), "black": ("group", "tests"), "click": ("group", "tests"),
    "platformdirs": ("group", "test"), "isort": ("group", "dev"),
    "markdown-it-py": ("extra", "testing"), "python-dotenv": ("req", "requirements.txt"),
    "python-tabulate": ("list", ["pytest"]), "sqlparse": ("list", ["pytest"]),
}


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def git(repo, *a):
    p = sh(["git", "-C", str(repo), *a])
    if p.returncode: raise RuntimeError(f"git {a}: {p.stderr[:300]}")
    return p.stdout


def expand(groups, name):
    out = []
    for item in groups[name]:
        if isinstance(item, dict): out += expand(groups, item["include-group"])
        else: out.append(item)
    return out


def deps(t, wt):
    kind, val = DEPRULE[t["repo"]]
    pp = tomllib.loads((wt / "pyproject.toml").read_text())
    if kind == "group": return [f"-e", str(wt)], expand(pp["dependency-groups"], val)
    if kind == "extra": return ["-e", f"{wt}[{val}]"], []
    if kind == "req":
        lines = [l.split("#")[0].strip() for l in (wt / val).read_text().splitlines()]
        return ["-e", str(wt)], [l for l in lines if l and not l.startswith("-")]
    return ["-e", str(wt)], list(val)


def summary(out):
    lines = [l for l in out.strip().splitlines() if l.strip()]
    return lines[-1][:240] if lines else ""


def run_cmd(t, wt, venv, tag, logdir):
    argv = shlex.split(t["test_command"])
    assert argv[0] == "python"
    argv[0] = str(venv / "bin/python")
    env = dict(os.environ, VIRTUAL_ENV=str(venv), PATH=f"{venv/'bin'}:{os.environ['PATH']}", PYTHONDONTWRITEBYTECODE="1")
    env.pop("PYTHONPATH", None)
    try:
        p = sh(argv, cwd=wt, env=env, timeout=TIMEOUT)
        rc, out = p.returncode, p.stdout + "\n--- stderr ---\n" + p.stderr
    except subprocess.TimeoutExpired as e:
        rc, out = "timeout", str(e.stdout or "")[-4000:]
    (logdir / f"{tag}.log").write_text(out)
    coll = bool(re.search(r"ERROR collecting|errors? during collection", out))
    coll_hidden = coll and any(re.search(r"ERROR collecting " + re.escape(f), out) for f in t["hidden_test_files"])
    return {"rc": rc, "summary": summary(p.stdout if rc != "timeout" else out), "collection_error": coll,
            "collection_error_in_hidden": coll_hidden}


def task(t):
    n, repo = t["task"], REPOS / t["repo"]
    wt, venv, logdir = RUN / "wt" / f"t{n}", RUN / "venvs" / f"t{n}", RUN / "logs" / f"t{n}"
    logdir.mkdir(parents=True, exist_ok=True)
    rec = {"task": n, "repo": t["repo"], "parent_sha": t["parent_sha"], "fix_sha": t["fix_sha"],
           "test_command": t["test_command"], "hidden_test_files": t["hidden_test_files"]}
    if wt.exists(): sh(["git", "-C", str(repo), "worktree", "remove", "--force", str(wt)]); shutil.rmtree(wt, ignore_errors=True)
    git(repo, "worktree", "add", "--detach", str(wt), t["parent_sha"])
    pkg, extra = deps(t, wt)
    rec["deps"] = {"rule": DEPRULE[t["repo"]], "install_args": [a.replace(str(wt), "<wt>") for a in pkg] + extra}
    if venv.exists(): shutil.rmtree(venv)
    env = dict(os.environ, UV_CACHE_DIR=str(RUN / "uv-cache"), UV_PYTHON_DOWNLOADS="never")
    p = sh(["uv", "venv", "-q", "--python", PYVER, str(venv)], env=env)
    if p.returncode: rec.update(admission="setup-fail", reason="venv: " + p.stderr[-300:]); return rec
    p = sh(["uv", "pip", "install", "--python", str(venv / "bin/python"), *pkg, *extra], env=env, timeout=1800)
    (logdir / "install.log").write_text(p.stdout + "\n--- stderr ---\n" + p.stderr)
    if p.returncode: rec.update(admission="setup-fail", reason="install: " + p.stderr[-400:]); return rec
    fr = sh(["uv", "pip", "freeze", "--python", str(venv / "bin/python")], env=env).stdout
    (logdir / "freeze.txt").write_text(fr)
    rec["freeze_sha256"] = hashlib.sha256(fr.encode()).hexdigest()
    # (b) parent passes
    rec["b"] = run_cmd(t, wt, venv, "b_parent", logdir)
    # (a) hidden tests from fix applied to parent tree
    git(wt, "checkout", t["fix_sha"], "--", *t["hidden_test_files"])
    rec["a"] = run_cmd(t, wt, venv, "a_hidden_on_parent", logdir)
    # (c) diagnostic: fix tree
    git(wt, "checkout", "-f", "--detach", t["fix_sha"])
    rec["c_diag"] = run_cmd(t, wt, venv, "c_fix_tree", logdir)
    b_ok = rec["b"]["rc"] == 0
    a_ok = rec["a"]["rc"] == 1 or (rec["a"]["rc"] == 2 and rec["a"]["collection_error_in_hidden"])
    flags = []
    if rec["a"]["rc"] == 2 and a_ok: flags.append("collection")
    if a_ok and b_ok and rec["c_diag"]["rc"] != 0: flags.append("oracle-env")
    rec.update(a_ok=a_ok, b_ok=b_ok, flags=flags, admission="admitted" if (a_ok and b_ok) else "not-admitted")
    return rec


if __name__ == "__main__":
    assert hashlib.sha256(MANIFEST.read_bytes()).hexdigest() == MANIFEST_SHA, "manifest changed"
    m = json.loads(MANIFEST.read_text())
    sel = {int(x) for x in sys.argv[1:]}
    RUN.mkdir(parents=True, exist_ok=True)
    res = []
    for t in m["tasks"]:
        if sel and t["task"] not in sel: continue
        try: rec = task(t)
        except Exception as e: rec = {"task": t["task"], "repo": t["repo"], "admission": "error", "reason": repr(e)[:400]}
        res.append(rec)
        print(t["task"], t["repo"], rec.get("admission"), rec.get("flags", ""),
              "| b", rec.get("b", {}).get("rc"), "a", rec.get("a", {}).get("rc"), "c", rec.get("c_diag", {}).get("rc"),
              "|", rec.get("reason", "")[:120], flush=True)
    name = "admission_am01.json" if not sel else f"admission_am01_{'_'.join(map(str, sorted(sel)))}.json"
    (RUN / name).write_text(json.dumps(res, indent=1))
    if not sel: shutil.copy(RUN / name, HERE / "data" / name)
