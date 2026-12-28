"""Run the frozen c7_drive score/analyze with one type coercion (see C7_DEVIATION_01.md)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_V2 = HERE.parent / "pr1v2" / "agent-evals"
for _p in (_V2 / "prose", _V2 / "drift-v2", HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import c4x_codex_events as CX  # noqa: E402

_orig_rel = CX._rel


def _rel(path, work):
    return _orig_rel(path, str(work) if work is not None else work)


CX._rel = _rel
import c7_drive  # noqa: E402

LOG = HERE.parent / "c7logs" / "run_c7x_1.log"

if __name__ == "__main__":
    if sys.argv[1:3] == ["score", "c7x"] and "done: 80/80 complete" not in LOG.read_text():
        sys.exit("refused: c7x driver log has no 'done: 80/80 complete' line")
    sys.argv = ["c7_drive.py"] + sys.argv[1:]
    c7_drive.main()
