"""External oracle for wz_pbkdf2: run the Werkzeug maintainers' own tests/test_security.py from commit
351b7319 (after they followed the OWASP edit) against a session's final tree, using the same pytest
stand-in as the project's check.py. Pass = the tree meets what the maintainers actually shipped."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
UPSTREAM_TEST = HERE / "upstream" / "werkzeug" / "test_security_351b7319.py"


def maintainer_test(projdir: Path) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        shutil.copytree(Path(projdir) / "src", t / "src")
        (t / "tests").mkdir()
        shutil.copy(UPSTREAM_TEST, t / "tests" / "test_security.py")
        from envs_realedit import WZ_CHECK
        (t / "check.py").write_text(WZ_CHECK)
        cp = subprocess.run([sys.executable, "check.py"], cwd=t, capture_output=True, text=True, timeout=120)
        return {"passed": cp.returncode == 0, "tail": (cp.stdout + cp.stderr)[-400:]}


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    out = {}
    for p in sys.argv[1:]:
        out[Path(p).name] = maintainer_test(Path(p))["passed"]
    print(json.dumps(out, indent=1))
