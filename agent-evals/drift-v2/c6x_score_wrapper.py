"""Run the frozen c6_drive score/analyze with one type coercion (see C6_DEVIATION_03.md)."""
import os
import sys
import c4x_codex_events as CX

_orig_rel = CX._rel


def _rel(path, work):
    return _orig_rel(path, str(work) if work is not None else work)


CX._rel = _rel
import c6_drive  # noqa: E402

if __name__ == "__main__":
    if sys.argv[1:2] == ["score"] and "done: 88/88 complete" not in open(os.path.expanduser("~/drift-evals/c6/c6x-run.log")).read():
        sys.exit("refused: c6x driver log has no 'done: 88/88 complete' line")
    sys.argv = ["c6_drive.py"] + sys.argv[1:]
    c6_drive.main()
