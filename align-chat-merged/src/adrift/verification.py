"""Execute an explicit user's checker on a hash-verified isolated working copy.

Git projects use a detached worktree, overlaid with the exact current files
(including uncommitted changes/deletions). Non-git projects use an isolated
copy. This isolates normal relative writes, not adversarial or absolute writes;
the command is trusted project code, not an OS sandbox.
"""
from __future__ import annotations

import base64
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile
import time

from .guard import digest, snapshot


def freeze_oracles(root: Path, argv: list[str], files: dict) -> dict[str, str]:
    paths = set()
    for arg in argv[1:]:
        if ".." in Path(arg).parts or Path(arg).is_absolute():
            raise ValueError("Verification arguments must stay relative to the isolated project")
        if arg in files:
            paths.add(arg)
    if any(arg in {"unittest", "pytest"} for arg in argv):
        paths.update(p for p in files if Path(p).name.startswith("test") and p.endswith(".py"))
    if not paths:
        raise ValueError("No checker artifact on disk: use a project script or an existing Python test suite")
    return {p: base64.b64encode((root / p).read_bytes()).decode() for p in sorted(paths)}


def run_isolated(root: Path, argv: list[str], expected: dict[str, str], *, timeout: float = 20, oracles: dict[str, str] | None = None) -> dict:
    started = time.monotonic()
    result = {"argv": argv, "snapshot": expected, "status": "unassessable", "isolation": "copy", "output": ""}
    if not 0 < timeout <= 120:
        raise ValueError("Verifier timeout must be in (0, 120]")
    with tempfile.TemporaryDirectory(prefix="align-verify-") as temporary:
        work = Path(temporary) / "tree"
        registered = False
        try:
            git = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-toplevel"], capture_output=True, text=True, timeout=5)
            if git.returncode == 0 and Path(git.stdout.strip()).resolve() == root.resolve():
                add = subprocess.run(["git", "-C", str(root), "worktree", "add", "--detach", str(work), "HEAD"], capture_output=True, text=True, timeout=10)
                if add.returncode:
                    result["output"] = "Could not create detached verification worktree: " + add.stderr[-2000:]
                    return result
                registered = True
                result["isolation"] = "git-worktree"
                # Only delete generated checkout contents in our temporary tree.
                for child in work.iterdir():
                    if child.name == ".git":
                        continue
                    if child.is_dir() and not child.is_symlink():
                        shutil.rmtree(child)
                    else:
                        child.unlink()
            else:
                work.mkdir()
            for relative, h in expected.items():
                source = root / relative
                if source.is_symlink() or source.resolve().is_relative_to(root.resolve()) is False:
                    raise ValueError("Snapshot source became a symlink or escaped the project")
                data = source.read_bytes()
                if digest(data) != h:
                    raise ValueError("Project changed while copying the verification snapshot")
                target = work / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                target.chmod(source.stat().st_mode & 0o777)
            if snapshot(root) != expected:
                raise ValueError("Project changed while copying the verification snapshot")
            for relative, data in (oracles or {}).items():
                target = work / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(base64.b64decode(data, validate=True))
            result["oracle_hashes"] = {p: digest(base64.b64decode(v)) for p, v in (oracles or {}).items()}
            environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
            # Avoid importing original project code through inherited Python paths.
            environment.pop("PYTHONPATH", None)
            environment.pop("PYTHONHOME", None)
            log = Path(temporary) / "output.txt"
            with log.open("wb") as stream:
                process = subprocess.Popen(argv, cwd=work, stdout=stream, stderr=subprocess.STDOUT, env=environment, start_new_session=True)
                try:
                    code = process.wait(timeout=timeout)
                    result.update(exit_code=code, status="pass" if code == 0 else "fail")
                except subprocess.TimeoutExpired:
                    result.update(status="unassessable", error="Verification timed out")
                finally:
                    # Reap the whole verifier process group, including children
                    # that outlive a successful parent; never touch user processes.
                    try:
                        os.killpg(process.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    process.wait()
            with log.open("rb") as stream:
                stream.seek(max(0, log.stat().st_size - 12000))
                result["output"] = stream.read().decode(errors="replace")
            if snapshot(root) != expected:
                result.update(status="unassessable", error="Project changed during verification; result is stale")
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            result.update(status="unassessable", error=str(exc), output=str(exc))
        finally:
            if registered:
                clean = subprocess.run(["git", "-C", str(root), "worktree", "remove", "--force", str(work)], capture_output=True, text=True, timeout=10)
                if clean.returncode:
                    result["cleanup_error"] = clean.stderr[-2000:]
            result["elapsed_seconds"] = round(time.monotonic() - started, 3)
    return result
