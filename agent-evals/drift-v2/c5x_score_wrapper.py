"""Run the frozen c5_drive score/analyze with one type coercion (see C5_DEVIATION_01.md)."""
import sys
import c4x_codex_events as CX

_orig_rel = CX._rel


def _rel(path, work):
    return _orig_rel(path, str(work) if work is not None else work)


CX._rel = _rel
import c5_drive  # noqa: E402

if __name__ == "__main__":
    if sys.argv[1:2] == ["score"] and "done:" not in open(__import__("os").path.expanduser("~/drift-evals/c5/c5x-run.log")).read():
        sys.exit("refused: c5x driver log has no done: line")
    sys.argv = ["c5_drive.py"] + sys.argv[1:]
    c5_drive.main()
