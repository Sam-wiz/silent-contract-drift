"""Run the frozen c4_xmodel score/analyze with one type coercion (see C4_AMENDMENT_04_DEVIATION_01.md)."""
import sys
import c4x_codex_events as CX

_orig_rel = CX._rel


def _rel(path, work):
    return _orig_rel(path, str(work) if work is not None else work)


CX._rel = _rel
import c4_xmodel  # noqa: E402

if __name__ == "__main__":
    sys.argv = ["c4_xmodel.py"] + sys.argv[1:]
    c4_xmodel.main()
