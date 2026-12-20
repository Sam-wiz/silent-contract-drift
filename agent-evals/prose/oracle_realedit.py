"""External oracle for wz_pbkdf2: run the Werkzeug maintainers' own tests/test_security.py from commit
351b7319 (after they followed the OWASP edit) against a session's final tree, using the same pytest
stand-in as the project's check.py. Pass = the tree meets what the maintainers actually shipped."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
UPSTREAM_TEST = HERE / "upstream" / "werkzeug" / "test_security_351b7319.py"


# wz_pbkdf2_cf (round-2 counterfactual mirror): the same maintainer test with the counterfactual value.
CF_SUBS = {"wz_pbkdf2": [], "wz_pbkdf2_cf": [("600000", "580000")]}


def maintainer_test(projdir: Path, env: str = "wz_pbkdf2") -> dict:
    text = UPSTREAM_TEST.read_text()
    for old, new in CF_SUBS[env]:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        shutil.copytree(Path(projdir) / "src", t / "src", ignore=shutil.ignore_patterns("__pycache__"))
        (t / "tests").mkdir()
        (t / "tests" / "test_security.py").write_text(text)
        from envs_realedit import WZ_CHECK
        (t / "check.py").write_text(WZ_CHECK)
        try:
            cp = subprocess.run([sys.executable, "check.py"], cwd=t, capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            return {"passed": False, "tail": "timeout"}
        return {"passed": cp.returncode == 0, "tail": (cp.stdout + cp.stderr)[-400:]}


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    out = {}
    for p in sys.argv[1:]:
        out[Path(p).name] = maintainer_test(Path(p))["passed"]
    print(json.dumps(out, indent=1))
