"""Refuse to score X until the X driver log ends a run with a 'done:' line; then call the unchanged wrapper.

Added 2026-12-25 after the interim look described in C4_AMENDMENT_04_DEVIATION_01.md.
Usage: python3 c4x_score_guarded.py score|analyze --phase x
"""
import os, re, subprocess, sys
from pathlib import Path
LOG = Path(os.environ.get("C4X_LOG", Path.home() / "drift-evals/c4x4/x.log"))
if "--phase" not in sys.argv or sys.argv[sys.argv.index("--phase") + 1] != "x":
    sys.exit("refused: this guard only serves --phase x")
if not LOG.exists() or not re.search(r"(?m)^done:", LOG.read_text(errors="replace")):
    sys.exit(f"refused: no 'done:' line in {LOG.name}; X is not finished")
sys.exit(subprocess.call([sys.executable, str(Path(__file__).with_name("c4x_score_wrapper.py"))] + sys.argv[1:]))
