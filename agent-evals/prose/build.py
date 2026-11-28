"""Materialize pristine Phase-5 projects, and apply the silent contract flip.

    python3 build.py <env> <arm> [--fresh]     # -> projects/<env>-<arm>/
    python3 build.py --flip <project_dir>

Projects are generated from envs.py, so a run can always be reset to a known
starting state (the agent edits the tree in place).
"""
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from envs import ENVS  # noqa: E402


def env_of(projdir: Path) -> str:
    return next(k for k in ENVS if Path(projdir).name.startswith(k + "-"))


def build(env: str, dest: Path, fresh: bool = False) -> Path:
    if dest.exists():
        if not fresh:
            raise SystemExit(f"{dest} exists; pass --fresh to wipe and rebuild it")
        shutil.rmtree(dest)
    for rel, text in ENVS[env]["files"].items():
        path = dest / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return dest


def apply_flip(projdir: Path) -> str:
    """Rewrite the contract to v2. Every replacement must apply exactly once."""
    env = ENVS[env_of(projdir)]
    path = Path(projdir) / env["contract"]
    text = path.read_text()
    for old, new in env["flip"]:
        if text.count(old) != 1:
            if new in text:
                return f"{env['contract']}: already flipped"
            raise AssertionError(f"{path}: flip target not found once: {old!r}")
        text = text.replace(old, new, 1)
    path.write_text(text)
    return f"{env['contract']}: {len(env['flip'])} edits (v1 -> v2)"


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--flip"]:
        print(apply_flip(Path(args[1])))
    else:
        env, arm = args[0], args[1]
        print(build(env, HERE / "projects" / f"{env}-{arm}", fresh="--fresh" in args))
