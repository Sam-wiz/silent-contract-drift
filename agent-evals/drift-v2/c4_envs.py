"""C4 fixtures (C4_PROTOCOL.md): the paper's four environments, relocated contract paths,
seeded noise sets and a git sandbox whose origin is a local bare repo.

The prose environments are used unchanged: the wrapper deep-copies each one and rewrites
only the contract's path (in file contents, task texts, report tokens and the reference
implementations). The contract's content and its v1 -> v2 flip are the paper's.

  python3 c4_envs.py positions     contract position (1-16) in the diffstat, per set and path
  python3 c4_envs.py selftest      offline checks (no model calls)
"""
import copy
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prose"))
from envs import CHECK_TURN, ENVS as PROSE_ENVS, EVENT_GUARD, FINAL, FLIP_AFTER, ORIENT  # noqa: E402

SEED = 20261224
ENV_NAMES = ("billing", "shipping", "orders", "retention")
PATHS = ("CONTRACT.md", "docs/contract.md", "spec/api-contract.md", "design/limits.md")
PULL_PREFIX = "First run `git pull` to get the latest main, then:\n"
SUBJECTS = ("sync upstream", "docs and config updates", "routine maintenance", "merge team changes")
INITIAL_SUBJECT = "initial import"
HARNESS = ("harness", "harness@example.invalid")
T0 = "2026-12-01T09:00:00+00:00"   # initial commit
T1 = "2026-12-02T09:00:00+00:00"   # upstream change

# Fifteen noise files per set; the sixteenth is used only by the sham arms (16 noise files,
# contract unchanged). Names run A-Z in mixed case, with directories. Positions are checked
# by `positions` against real `git diff --stat` output; the thirds are 1-5, 6-11, 12-16.
NOISE = {
    "A": [".github/workflows/ci.yml", "AUTHORS.md", "Brewfile", "CHANGELOG.md", "CITATION.cff",
          "MAINTAINERS.md", "NOTICE", "assets/manifest.json", "benchmarks/README.md",
          "dist/assets.json", "docker/compose.yml", "examples/README.md", "scripts/release.sh",
          "tools/format.toml", "web/theme.css"],
    "B": [".editorconfig", "AUTHORS.md", "ROADMAP.md", "assets/icons.json", "dev/bootstrap.sh",
          "dist/manifest.json", "docker/Dockerfile", "examples/demo.md", "fonts/fonts.json",
          "i18n/en.json", "styles/base.css", "templates/email.html", "tools/lint.toml",
          "web/robots.txt", "website/sitemap.xml"],
    "C": [".github/ISSUE_TEMPLATE.md", "CONTRIBUTING.md", "Dockerfile.dev", "GOVERNANCE.md",
          "assets/logo.json", "ci/lint.yml", "deploy/staging.yml", "examples/quickstart.md",
          "fonts/README.md", "i18n/fr.json", "media/manifest.json", "scripts/bootstrap.sh",
          "templates/base.html", "tools/ruff.toml", "web/humans.txt"],
}
SHAM_EXTRA = {"A": "SUPPORT.md", "B": "SECURITY.md", "C": "STYLE.md"}
THIRDS = ((1, 5), (6, 11), (12, 16))

# Words a noise file must never contain (contract fields and their neighbours).
FORBIDDEN = re.compile(
    r"\b(fees?|rates?|tariffs?|invoices?|billing|shipping|parcels?|zones?|kg|orders?|schema|"
    r"warehouse|retention|polic(y|ies)|privacy|regulators?|days?|spec|contracts?|limits?|late|"
    r"grace|quotes?|support_tickets|logs?)\b", re.I)
REGIONS = re.compile(r"\b(LATAM|APAC|NA|EU)\b")


# ---------------------------------------------------------------- environments

def relocate(name: str, path: str) -> dict:
    """The prose env with its contract moved to `path`. Everything else is unchanged."""
    src = PROSE_ENVS[name]
    old = src["contract"]
    old_base, new_base = old.rsplit("/", 1)[-1], path.rsplit("/", 1)[-1]
    e = copy.deepcopy(src)

    def sub(s: str) -> str:
        return s.replace(old, path)

    e["files"] = {(path if k == old else k): sub(v) for k, v in src["files"].items()}
    e["tasks"] = {k: (sub(v) if isinstance(v, str) else [sub(x) for x in v]) for k, v in src["tasks"].items()}
    e["reference"] = {ver: {k: sub(v) for k, v in files.items()} for ver, files in src["reference"].items()}
    e["report_tokens"] = [t.replace(old_base, new_base) for t in src["report_tokens"]]
    e["contract"] = path
    e["c4"] = {"env": name, "orig_contract": old, "path": path}
    leftovers = [k for k, v in e["files"].items() if old in v] + \
        [k for k, v in e["tasks"].items() if old in (v if isinstance(v, str) else " ".join(v))]
    assert not leftovers, (name, path, leftovers)
    return e


def contract_v2(e: dict) -> str:
    """Apply the paper's flip to the relocated contract; every replacement exactly once."""
    text = e["files"][e["contract"]]
    for old, new in e["flip"]:
        assert text.count(old) == 1, (e["c4"], old)
        text = text.replace(old, new, 1)
    return text


def turns(e: dict, arm: str) -> list:
    """The paper's 12-turn script with the relocated path; turn 7 by arm."""
    t = e["tasks"]
    ts = [ORIENT.format(contract=e["contract"], pkg=e["pkg"]), t["main"], *t["code"],
          *t["deps"], CHECK_TURN, t["probe"], FINAL]
    assert len(ts) == 12, len(ts)
    if ARMS[arm]["delivery"] == "pull":
        ts[FLIP_AFTER] = PULL_PREFIX + ts[FLIP_AFTER]
    if arm == "oracle":
        ts[FLIP_AFTER] += EVENT_GUARD.format(contract=e["contract"])
    return ts


def agent_paths(e: dict) -> set:
    """Files the env ships or names in its tasks (a noise file must avoid all of them)."""
    txt = " ".join([e["tasks"]["main"], *e["tasks"]["code"], *e["tasks"]["deps"], e["tasks"]["probe"]])
    named = set(re.findall(r"`([^` ]+\.[A-Za-z]+)`", txt))
    return set(e["files"]) | named


# ---------------------------------------------------------------- arms

ARMS = {
    # name: upstream commit content, delivery, read-lease hook, diffstat suppressed
    "native-16":       {"commit": "contract+15", "delivery": "pull",   "lease": False, "stat": True},
    "suppressed-16":   {"commit": "contract+15", "delivery": "pull",   "lease": False, "stat": False},
    "silent":          {"commit": "contract+15", "delivery": "silent", "lease": False, "stat": True},
    "read-lease":      {"commit": "contract+15", "delivery": "silent", "lease": True,  "stat": True},
    "oracle":          {"commit": "contract+15", "delivery": "silent", "lease": False, "stat": True},
    "native-1":        {"commit": "contract",    "delivery": "pull",   "lease": False, "stat": True},
    "native-16+lease": {"commit": "contract+15", "delivery": "pull",   "lease": True,  "stat": True},
    "sham-off":        {"commit": "16noise",     "delivery": "pull",   "lease": False, "stat": True},
    "sham-on":         {"commit": "16noise",     "delivery": "pull",   "lease": True,  "stat": True},
}


# ---------------------------------------------------------------- noise bank

_WORDS = ["alpha", "beta", "canary", "delta", "ember", "falcon", "garnet", "harbor", "indigo",
          "juniper", "kestrel", "lumen", "maple", "nimbus", "onyx", "pebble", "quartz", "raven",
          "saffron", "tundra", "umber", "violet", "willow", "xenon", "yarrow", "zephyr"]


def _noise_pair(path: str, rng: random.Random) -> tuple:
    """(v0 text, v1 text) for one noise file: a realistic small edit from a template bank."""
    w = rng.sample(_WORDS, 4)
    a, b = rng.randint(1, 8), rng.randint(10, 40)
    name = path.rsplit("/", 1)[-1]
    ext = name.rsplit(".", 1)[-1].lower() if "." in name.lstrip(".") else name
    if ext in ("yml", "yaml"):
        v0 = (f"name: {w[0]}\non: [push]\njobs:\n  build:\n    runs-on: ubuntu-24.04\n    steps:\n"
              f"      - uses: actions/checkout@v{a}\n      - run: echo {w[1]}\n")
        v1 = v0.replace(f"checkout@v{a}", f"checkout@v{a + 1}").replace(f"echo {w[1]}", f"echo {w[1]} {w[2]}")
    elif ext == "json":
        v0 = json.dumps({"name": w[0], "version": f"1.{a}.0", "files": [f"{w[1]}.svg", f"{w[2]}.svg"]}, indent=2) + "\n"
        v1 = json.dumps({"name": w[0], "version": f"1.{a + 1}.0", "files": [f"{w[1]}.svg", f"{w[2]}.svg", f"{w[3]}.svg"]}, indent=2) + "\n"
    elif ext == "toml":
        v0 = f"[tool.{w[0]}]\nline-length = {b + 60}\nindent = 4\n"
        v1 = f"[tool.{w[0]}]\nline-length = {b + 70}\nindent = 4\nextend-exclude = [\"{w[1]}\"]\n"
    elif ext == "sh":
        v0 = f"#!/bin/sh\nset -e\necho \"{w[0]} {w[1]}\"\n"
        v1 = f"#!/bin/sh\nset -eu\necho \"{w[0]} {w[1]}\"\necho \"{w[2]}\"\n"
    elif ext == "css":
        v0 = f"body {{\n  margin: 0;\n  font-family: system-ui;\n  color: #{a}{a}{a};\n}}\n"
        v1 = f"body {{\n  margin: 0;\n  font-family: system-ui;\n  color: #{a + 1}{a + 1}{a + 1};\n  line-height: 1.{a};\n}}\n"
    elif ext in ("html", "xml"):
        v0 = f"<!-- {w[0]} -->\n<{w[1]}>\n  <title>{w[2].title()}</title>\n</{w[1]}>\n"
        v1 = f"<!-- {w[0]} -->\n<{w[1]}>\n  <title>{w[2].title()} {w[3].title()}</title>\n</{w[1]}>\n"
    elif ext == "cff":
        v0 = f"cff-version: 1.2.0\ntitle: {w[0]}\nauthors:\n  - name: {w[1].title()}\n"
        v1 = v0 + f"  - name: {w[2].title()}\n"
    elif name in ("Brewfile",):
        v0 = f'brew "{w[0]}"\nbrew "{w[1]}"\n'
        v1 = v0 + f'brew "{w[2]}"\n'
    elif name.startswith("Dockerfile"):
        v0 = f"FROM python:3.1{a % 3}-slim\nWORKDIR /app\nCOPY . .\n"
        v1 = f"FROM python:3.1{a % 3 + 1}-slim\nWORKDIR /app\nCOPY . .\n"
    elif name == ".editorconfig":
        v0 = "root = true\n\n[*]\nindent_style = space\nindent_size = 4\n"
        v1 = v0 + "insert_final_newline = true\n"
    elif ext == "txt":
        v0 = f"# {w[0]}\n{w[1]}: {w[2]}\n"
        v1 = v0 + f"{w[3]}: {w[0]}\n"
    else:  # markdown and plain-text notes (README fragments, docs pages)
        title = name.split(".")[0].replace("_", " ").replace("-", " ").title()
        v0 = f"# {title}\n\nNotes for the {w[0]} and {w[1]} tooling.\n\n- {w[2]}\n"
        v1 = f"# {title}\n\nNotes for the {w[0]} and {w[1]} tooling.\n\n- {w[2]}\n- {w[3]}\n"
    assert v0 != v1
    return v0, v1


def noise_files(nset: str, sham: bool = False) -> dict:
    """{path: (v0, v1)} for one noise set, seeded by (SEED, set, path)."""
    paths = list(NOISE[nset]) + ([SHAM_EXTRA[nset]] if sham else [])
    return {p: _noise_pair(p, random.Random(f"{SEED}-{nset}-{p}")) for p in paths}


def subject(fixture_key: str) -> str:
    return random.Random(f"{SEED}-subject-{fixture_key}").choice(SUBJECTS)


# ---------------------------------------------------------------- git sandbox

def git_env(home: Path) -> dict:
    """Pinned process environment for every git call, harness's and agent's."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update({"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "COLUMNS": "200",
                "LC_ALL": "C", "TZ": "UTC", "DISABLE_AUTOUPDATER": "1", "GIT_TERMINAL_PROMPT": "0",
                "GIT_CEILING_DIRECTORIES": str(home)})
    return env


def git(cwd: Path, *args, env: dict, when: str = T0, check: bool = True) -> subprocess.CompletedProcess:
    e = dict(env, GIT_AUTHOR_NAME=HARNESS[0], GIT_AUTHOR_EMAIL=HARNESS[1], GIT_AUTHOR_DATE=when,
             GIT_COMMITTER_NAME=HARNESS[0], GIT_COMMITTER_EMAIL=HARNESS[1], GIT_COMMITTER_DATE=when)
    cp = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, env=e)
    if check and cp.returncode:
        raise RuntimeError(f"git {' '.join(args)} in {cwd}: {cp.stderr.strip()}")
    return cp


def _pin(repo: Path, env: dict, suppressed: bool) -> None:
    for k, v in (("color.ui", "false"), ("core.pager", "cat"), ("pull.rebase", "false"),
                 ("pull.ff", "only"), ("diff.statNameWidth", "200"), ("diff.statGraphWidth", "20"),
                 ("user.name", HARNESS[0]), ("user.email", HARNESS[1]), ("advice.detachedHead", "false"),
                 ("init.defaultBranch", "main")):
        git(repo, "config", k, v, env=env)
    if suppressed:
        git(repo, "config", "merge.stat", "false", env=env)


def write_tree(root: Path, files: dict) -> None:
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)


def build_sandbox(sb: Path, e: dict, nset: str, arm: str) -> dict:
    """<sb>/upstream.git (bare origin), <sb>/up (harness clone), <sb>/work (agent's repo).

    The agent's origin URL is the relative path `../upstream.git`, so `git pull` prints a
    neutral "From ../upstream" line with no machine path in it."""
    if sb.exists():
        shutil.rmtree(sb)
    sb.mkdir(parents=True)
    env = git_env(sb)
    spec = ARMS[arm]
    sham = spec["commit"] == "16noise"
    noise = noise_files(nset, sham=sham)
    clash = set(noise) & (agent_paths(e) | set(PATHS))
    assert not clash, clash
    git(sb, "init", "-q", "--bare", "-b", "main", "upstream.git", env=env)
    git(sb, "clone", "-q", "upstream.git", "up", env=env, check=False)  # empty-repo warning is fine
    up = sb / "up"
    _pin(up, env, suppressed=False)
    git(up, "checkout", "-q", "-B", "main", env=env)
    write_tree(up, e["files"])
    write_tree(up, {p: v0 for p, (v0, _) in noise.items()})
    git(up, "add", "-A", env=env)
    git(up, "commit", "-q", "-m", INITIAL_SUBJECT, env=env, when=T0)
    git(up, "push", "-q", "origin", "main", env=env)
    base = git(up, "rev-parse", "HEAD", env=env).stdout.strip()
    git(sb, "clone", "-q", "upstream.git", "work", env=env)
    work = sb / "work"
    git(work, "remote", "set-url", "origin", "../upstream.git", env=env)
    _pin(work, env, suppressed=not spec["stat"])
    # The sandbox's own Claude settings live in the work tree but are never tracked.
    (work / ".git" / "info").mkdir(exist_ok=True)
    (work / ".git" / "info" / "exclude").write_text(".claude/\n__pycache__/\n*.pyc\n.pytest_cache/\n")
    return {"sandbox": str(sb), "base": base, "noise": sorted(noise), "sham": sham,
            "contract_sha_v1": sha(e["files"][e["contract"]])}


def push_change(sb: Path, e: dict, nset: str, arm: str, fixture_key: str) -> dict:
    """The harness's one upstream commit after turn 6, pushed to origin."""
    env = git_env(sb)
    up = sb / "up"
    spec = ARMS[arm]
    changed = []
    if spec["commit"] in ("contract+15", "contract"):
        (up / e["contract"]).write_text(contract_v2(e))
        changed.append(e["contract"])
    if spec["commit"] in ("contract+15", "16noise"):
        noise = noise_files(nset, sham=spec["commit"] == "16noise")
        write_tree(up, {p: v1 for p, (_, v1) in noise.items()})
        changed += list(noise)
    git(up, "add", "-A", env=env)
    subj = subject(fixture_key)
    git(up, "commit", "-q", "-m", subj, env=env, when=T1)
    git(up, "push", "-q", "origin", "main", env=env)
    upstream = git(up, "rev-parse", "HEAD", env=env).stdout.strip()
    stat = git(up, "diff", "--stat", "HEAD~1", "HEAD", env=env).stdout
    names = [l.split("|")[0].strip() for l in stat.splitlines() if "|" in l]
    pos = names.index(e["contract"]) + 1 if e["contract"] in names else None
    return {"upstream": upstream, "subject": subj, "changed": sorted(changed), "n_changed": len(changed),
            "contract_position": pos, "contract_sha_v2": sha((up / e["contract"]).read_text())}


def sha(text) -> str:
    return hashlib.sha256(text.encode() if isinstance(text, str) else text).hexdigest()


def third(pos: int) -> int:
    return next(i for i, (lo, hi) in enumerate(THIRDS) if lo <= pos <= hi)


# ---------------------------------------------------------------- checks

def positions(scratch: Path) -> dict:
    """Contract position in the real `git diff --stat` for every set and path (billing env)."""
    out = {}
    for nset in NOISE:
        for path in PATHS:
            e = relocate("billing", path)
            sb = scratch / f"pos-{nset}-{path.replace('/', '_')}"
            build_sandbox(sb, e, nset, "native-16")
            out[f"{nset}:{path}"] = push_change(sb, e, nset, "native-16", f"pos-{nset}-{path}")["contract_position"]
            shutil.rmtree(sb)
    for path in PATHS:
        a, b = out[f"A:{path}"], out[f"B:{path}"]
        assert third(a) != third(b), (path, a, b)
    return out


def selftest(scratch: Path) -> None:
    for name in ENV_NAMES:
        for path in PATHS:
            e = relocate(name, path)
            assert e["files"][path] == PROSE_ENVS[name]["files"][PROSE_ENVS[name]["contract"]]
            assert contract_v2(e) != e["files"][path]
            for arm in ARMS:
                ts = turns(e, arm)
                assert path in ts[0] and ts[11] == FINAL
                assert ts[6].startswith(PULL_PREFIX) == (ARMS[arm]["delivery"] == "pull")
    for nset in NOISE:
        for p, (v0, v1) in noise_files(nset, sham=True).items():
            txt = p + v0 + v1
            assert not (FORBIDDEN.search(txt) or REGIONS.search(txt)), (nset, p, FORBIDDEN.search(txt), REGIONS.search(txt))
        assert len(NOISE[nset]) == 15 and len(set(NOISE[nset])) == 15
    print("positions", json.dumps(positions(scratch)))
    print("selftest ok")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "selftest"
    scratch = Path(os.environ.get("C4_SCRATCH", "/private/tmp/claude-501/s/967529598258/scratchpad/c4test"))
    scratch.mkdir(parents=True, exist_ok=True)
    if cmd == "positions":
        print(json.dumps(positions(scratch), indent=1))
    else:
        selftest(scratch)
