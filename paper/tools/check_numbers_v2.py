"""Trace every main-text number in paper/main.tex to a result file (not to an earlier draft).

A number passes if one of these holds:
  1. it appears as a token in a source listed in NUMBER_SOURCES.txt (result files only);
  2. it has d >= 1 decimals and some numeric literal in those sources rounds to it at d decimals;
  3. it is listed in LIT_NUMBERS.json (a figure quoted from a cited paper), that entry's
     context string occurs in the text and the same sentence (or table row) cites that key;
  4. it is listed in DERIVED.json, whose expression over traced numbers evaluates to it.
Single digits 0-9 are exempt (turn/arm counts). Figure environments are skipped.

Usage: python3 -E -s paper/tools/check_numbers_v2.py [paper/main.tex] [--trace out.json]
"""
import glob, json, pathlib, re, subprocess, sys
from decimal import Decimal, ROUND_HALF_UP, ROUND_HALF_EVEN, InvalidOperation

TOOLS = pathlib.Path(__file__).resolve().parent
ROOT = TOOLS.parent.parent
# thousands separators need exactly 3 digits, so "30,27,21" splits into three numbers;
# a minus sign counts only when not part of a range dash ("0.79--0.92").
NUM = re.compile(r"(?<![\w.\-])(?<!--)-?\d+(?:,\d{3})*(?:\.\d+)?(?:\\?%)?")
LIT = re.compile(r"-?\d+(?:\.\d+)?(?:[eE]-?\d+)?")


def strip(tex):
    tex = re.sub(r"(?<!\\)%.*", "", tex)
    tex = re.sub(r"\\begin\{(tikzpicture|axis)\}.*?\\end\{\1\}", " ", tex, flags=re.S)
    # verbatim fixture excerpts (contract text, diffs) are copies of fixture files, not results
    tex = re.sub(r"\\begin\{(lstlisting|verbatim)\}.*?\\end\{\1\}", " ", tex, flags=re.S)
    tex = re.sub(r"(\d)\{,?\}(\d{3})", r"\1,\2", tex)  # 10{,}000 thousands separator
    tex = re.sub(r"\\(label|ref|cite[tp]?|eqref|url|href|includegraphics|input|usepackage|documentclass|bibliography\w*|hypersetup|begin|end)\*?(\[[^\]]*\])?\{[^}]*\}", " ", tex)
    tex = re.sub(r"\\(vspace|hspace|setlength|addplot|pgfplotsset)\*?\{[^}]*\}", " ", tex)
    tex = re.sub(r"\[[0-9.]+(pt|em|ex|cm|in|mm)\]", " ", tex)
    tex = re.sub(r"[0-9.]+(pt|em|ex|cm|in|mm|\\(text|line|column)width)\b", " ", tex)
    return tex


APPENDIX = "--appendix" in sys.argv


def main_text(tex):
    if APPENDIX:  # appendices only: from \appendix to \end{document}
        return tex[tex.index(r"\appendix"):tex.index(r"\end{document}")]
    return tex[tex.index(r"\begin{document}"):tex.index(r"\bibliography{")]


def norm(t):
    return t.replace("\\%", "").replace("%", "").replace(",", "")


def sources():
    # only git-tracked files, so anyone with the repo sees the same corpus
    tracked = set(subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True,
                                 check=True).stdout.splitlines())
    out = []
    for line in (TOOLS / "NUMBER_SOURCES.txt").read_text().splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            hits = [h for h in sorted(glob.glob(str(ROOT / line)))
                    if str(pathlib.Path(h).relative_to(ROOT)) in tracked or h.endswith("CONTRACT_SIZES.json")]
            if not hits:
                sys.exit(f"NUMBER_SOURCES entry matches nothing: {line}")
            out += [pathlib.Path(h) for h in hits]
    return out


def rounds_to(lit, tok, d):
    try:
        v = Decimal(lit)
    except InvalidOperation:
        return False
    if not v.is_finite() or abs(v) > Decimal(10) ** 12 or -v.as_tuple().exponent <= d:
        return False  # only genuinely unrounded literals (more decimals than the paper shows)
    q = Decimal(1).scaleb(-d)
    try:
        return any(v.quantize(q, rounding=r) == Decimal(tok) for r in (ROUND_HALF_UP, ROUND_HALF_EVEN))
    except InvalidOperation:
        return False


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    trace_out = sys.argv[sys.argv.index("--trace") + 1] if "--trace" in sys.argv else None
    if trace_out in args:
        args.remove(trace_out)
    paper = pathlib.Path(args[0]) if args else ROOT / "paper" / "main.tex"
    raw = main_text(paper.read_text())
    body = strip(raw)
    toks = sorted({norm(m.group(0)) for m in NUM.finditer(body)})

    token_src, lits = {}, {}
    for p in sources():
        txt = p.read_text(errors="ignore")
        rel = str(p.relative_to(ROOT))
        for m in NUM.finditer(txt):
            src = token_src.setdefault(norm(m.group(0)), [])
            if rel not in src:
                src.append(rel)
        for m in LIT.finditer(txt):
            if "." in m.group(0) or "e" in m.group(0).lower():
                lits.setdefault(m.group(0), rel)
    lit_ok = json.loads((TOOLS / "LIT_NUMBERS.json").read_text())
    derived = json.loads((TOOLS / "DERIVED.json").read_text())

    trace, missing, bad_lit = {}, [], []
    for t in toks:
        if re.fullmatch(r"-?[0-9]", t):
            continue
        if t in lit_ok:
            # the cite must sit in the same sentence as the quoted figure, not merely somewhere in the paper
            sent = next((x for x in re.split(r"(?<=[.;])\s+(?=[A-Z\\])|\\\\", raw) if lit_ok[t]["context"] in x), "")
            if sent and re.search(r"\\cite[pt]?\{[^}]*\b" + re.escape(lit_ok[t]["cite"]) + r"\b", sent):
                trace[t] = {"how": "cited", "cite": lit_ok[t]["cite"]}
            else:
                bad_lit.append(t)
            continue
        if t in token_src:
            trace[t] = {"how": "token", "sources": token_src[t]}
            continue
        d = len(t.split(".")[1]) if "." in t else 0
        hit = next((s for lit, s in lits.items() if d >= 1 and rounds_to(lit, t, d)), None) if d else None
        if hit:
            trace[t] = {"how": "rounded", "source": hit}
        elif t in derived:
            missing.append(t)  # resolved below once all other tokens are traced
        else:
            missing.append(t)

    unresolved = []
    for t in missing:
        if t in derived:
            e = derived[t]
            deps = re.findall(r"\d+(?:\.\d+)?", e["expr"])
            undeclared = [x for x in deps if x not in trace and x not in token_src]
            val = eval(e["expr"], {"__builtins__": {"round": round}}, {})  # expressions are our own literal arithmetic
            d = len(t.split(".")[1]) if "." in t else 0
            if not undeclared and Decimal(repr(round(val, d + 6))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP) == Decimal(t):
                trace[t] = {"how": "derived", "expr": e["expr"]}
                continue
        unresolved.append(t)

    counts = {}
    for v in trace.values():
        counts[v["how"]] = counts.get(v["how"], 0) + 1
    print(f"distinct {'appendix' if APPENDIX else 'main-text'} numbers (excluding single digits): {len(trace) + len(unresolved) + len(bad_lit)}")
    print("traced: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    print(f"not traced: {len(unresolved) + len(bad_lit)}")
    for t in bad_lit:
        print(f"  {t!r}: quoted figure whose sentence does not cite {lit_ok[t]['cite']!r} (or context missing)")
    for t in unresolved:
        m = re.search(r"(?<![\w.])" + re.escape(t).replace(r"\.", r"\.") + r"(?![\w])", body.replace(",", ""))
        ctx = body.replace(",", "")[max(0, m.start() - 70):m.end() + 30].replace("\n", " ") if m else ""
        print(f"  {t!r}: ...{ctx}...")
    if trace_out:
        pathlib.Path(trace_out).write_text(json.dumps(trace, indent=1, sort_keys=True) + "\n")
    sys.exit(1 if unresolved or bad_lit else 0)


if __name__ == "__main__":
    main()
