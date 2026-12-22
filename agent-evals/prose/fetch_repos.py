"""Fetch the two upstream repositories the real-repo environments need.

    python3 fetch_repos.py            # into $DRIFT_REPOS, default ~/drift-evals/repos
    python3 fetch_repos.py --check    # only report what is present

Creates:
  bottle-0.13.2        git clone of bottlepy/bottle at tag 0.13.2 (ab49e0c2)
  werkzeug-5123559c    pallets/werkzeug at 5123559c (2023-03-04), .git removed, with pure-Python
                       markupsafe 2.1.2 copied into src/ (its C speedups are left out)

Without these, envs_real.py / envs_realedit.py skip bottle_limits, wz_pbkdf2 and bottle_hsts
(the constructed and published-standard environments still work). Needs git and network access.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

REPOS = Path(os.environ.get("DRIFT_REPOS", Path.home() / "drift-evals" / "repos"))
BOTTLE_SHA = "ab49e0c22491f8acfcb02e4a7b8c648843268233"
WZ_SHA = "5123559c"
MARKUPSAFE = "https://files.pythonhosted.org/packages/source/M/MarkupSafe/MarkupSafe-2.1.2.tar.gz"
MS_FILES = ("__init__.py", "_native.py", "py.typed")


def run(*cmd, cwd=None):
    subprocess.run(cmd, cwd=cwd, check=True)


def present():
    bottle = (REPOS / "bottle-0.13.2" / "bottle.py").exists()
    wz = (REPOS / "werkzeug-5123559c" / "src" / "werkzeug" / "security.py").exists()
    ms = (REPOS / "werkzeug-5123559c" / "src" / "markupsafe" / "__init__.py").exists()
    return {"bottle-0.13.2": bottle, "werkzeug-5123559c": wz and ms}


def fetch_bottle():
    dest = REPOS / "bottle-0.13.2"
    run("git", "clone", "--quiet", "https://github.com/bottlepy/bottle.git", str(dest))
    run("git", "checkout", "--quiet", BOTTLE_SHA, cwd=dest)


def fetch_werkzeug():
    dest = REPOS / "werkzeug-5123559c"
    with tempfile.TemporaryDirectory() as tmp:
        clone = Path(tmp) / "werkzeug"
        run("git", "clone", "--quiet", "https://github.com/pallets/werkzeug.git", str(clone))
        run("git", "checkout", "--quiet", WZ_SHA, cwd=clone)
        shutil.rmtree(clone / ".git")
        tgz = Path(tmp) / "ms.tar.gz"
        urllib.request.urlretrieve(MARKUPSAFE, tgz)
        with tarfile.open(tgz) as tf:
            tf.extractall(Path(tmp) / "ms", filter="data")
        ms_src = Path(tmp) / "ms" / "MarkupSafe-2.1.2" / "src" / "markupsafe"
        (clone / "src" / "markupsafe").mkdir()
        for name in MS_FILES:
            shutil.copy2(ms_src / name, clone / "src" / "markupsafe" / name)
        shutil.copytree(clone, dest)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    have = present()
    for name, ok in have.items():
        print(f"{'present' if ok else 'missing'}  {REPOS / name}")
    if a.check:
        sys.exit(0 if all(have.values()) else 1)
    if not shutil.which("git"):
        sys.exit("fetch_repos: git is required")
    REPOS.mkdir(parents=True, exist_ok=True)
    for name, fn in (("bottle-0.13.2", fetch_bottle), ("werkzeug-5123559c", fetch_werkzeug)):
        if have[name]:
            continue
        if (REPOS / name).exists():
            sys.exit(f"fetch_repos: {REPOS / name} exists but is incomplete; remove it and re-run")
        print(f"fetching {name} ...")
        fn()
    print("done:", present())


if __name__ == "__main__":
    main()
