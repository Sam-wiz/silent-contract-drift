"""Write paper/ABSTRACT_ARXIV.txt from the abstract in paper/main.tex (one source for both).

    python3 paper/tools/make_abstract.py            # from the repo root; rewrites ABSTRACT_ARXIV.txt
    python3 paper/tools/make_abstract.py --check    # writes nothing; exit 1 if the file is stale or too long

Conversion: ~ becomes a space, \\texttt{x} and \\emph{x} become x, \\ldots{} becomes ..., TeX quotes
become straight quotes, and $x$ math keeps its content. arXiv limits the abstract to 1,920 characters;
this project keeps it at 1,900 or fewer for a margin.
"""
import re
import sys
from pathlib import Path

PAPER = Path(__file__).resolve().parents[1]
LIMIT = 1900  # project limit; arXiv allows 1,920


def plain():
    tex = (PAPER / "main.tex").read_text()
    body = re.search(r"\\begin\{abstract\}(.*?)\\end\{abstract\}", tex, re.S).group(1).strip()
    body = re.sub(r"\\(?:texttt|emph|textbf)\{([^{}]*)\}", r"\1", body)
    body = body.replace("\\ldots{}", "...").replace("\\ldots", "...")
    body = body.replace("``", '"').replace("''", '"').replace("`", "'")
    body = body.replace("~", " ").replace("\\%", "%").replace("\\_", "_")
    body = re.sub(r"\$([^$]*)\$", r"\1", body)
    body = re.sub(r"\s+", " ", body)
    if "\\" in body or "{" in body or "}" in body:
        raise SystemExit(f"unconverted TeX left in the abstract: {body!r}")
    return body + "\n"


def main():
    text = plain()
    n = len(text.rstrip("\n"))
    out = PAPER / "ABSTRACT_ARXIV.txt"
    print(f"abstract: {n} characters (limit {LIMIT})")
    if "--check" in sys.argv[1:]:
        ok = out.exists() and out.read_text() == text and n <= LIMIT
        print("ABSTRACT_ARXIV.txt matches main.tex" if ok else "ABSTRACT_ARXIV.txt is stale or too long")
        return 0 if ok else 1
    if n > LIMIT:
        print("too long; not written")
        return 1
    out.write_text(text)
    print(f"wrote {out.relative_to(PAPER.parent)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
