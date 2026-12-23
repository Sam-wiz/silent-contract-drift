"""Check every number in the main text of paper/main.tex against reference sources.

A main-text number passes if it appears (as a token) in the reference corpus.
This is a presence check only: it cannot tell whether a number is attached to the
right claim, cohort or unit, so a passing run is not a verification of the text.

    python3 paper/tools/check_numbers.py              # merged paper vs itself plus the result files below
    python3 paper/tools/check_numbers.py --appendix   # same, but only the appendices count as reference
    python3 paper/tools/check_numbers.py NEW.tex REF.tex [extra sources...]

With no file arguments the reference is paper/main.tex itself plus DEFAULT_SOURCES, which
catches stray tokens (e.g. a number typed into the text that appears nowhere else) but
not a wrong number that also appears elsewhere. --appendix is a stricter diagnostic: it
lists main-text numbers that appear in no appendix and no result file (many are
legitimately main-text only, such as figure coordinates and costs).
"""
import re, sys, json, pathlib

NUM = re.compile(r"(?<![\w.])-?\d+(?:[.,]\d+)*(?:\\?%)?")

def strip(tex):
    tex = re.sub(r"(?<!\\)%.*", "", tex)                       # comments
    tex = re.sub(r"\\(label|ref|cite[tp]?|eqref|url|href|includegraphics|input|usepackage|documentclass|bibliography\w*|hypersetup|begin|end)\*?(\[[^\]]*\])?\{[^}]*\}", " ", tex)
    tex = re.sub(r"\\(vspace|hspace|setlength|addplot|pgfplotsset)\*?\{[^}]*\}", " ", tex)
    tex = re.sub(r"\[[0-9.]+(pt|em|ex|cm|in|mm)\]", " ", tex)
    tex = re.sub(r"[0-9.]+(pt|em|ex|cm|in|mm|\\(text|line|column)width)\b", " ", tex)
    return tex

def main_text(tex):
    s = tex.index(r"\begin{document}")
    e = tex.index(r"\bibliography{")
    return tex[s:e]

def tokens(text):
    out = []
    for m in NUM.finditer(text):
        t = m.group(0).replace("\\%", "%").rstrip("%")
        out.append(t)
    return out

def norm(t):
    return t.replace(",", "")

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_SOURCES = [  # result files the main text cites
    "agent-evals/prose/results/clean_rows.json", "agent-evals/prose/results/outcomes3.json",
    "agent-evals/prose/results/timely.json", "agent-evals/prose/results/stats.json",
    "agent-evals/prose/results/cluster_stats.json", "agent-evals/prose/results/owasp_summary.json",
    "agent-evals/prose/results/realedit_summary.json", "agent-evals/prose/results/summary_agy.json",
    "agent-evals/prose/results7/paired7.json", "agent-evals/prose/results_tn/summary.json",
    "agent-evals/mech/results_r2_confirm/analysis_r2a.json",
]
appendix_only = "--appendix" in sys.argv
args = [a for a in sys.argv[1:] if a != "--appendix"]
args = args or [str(ROOT / "paper/main.tex"), str(ROOT / "paper/main.tex")] + [str(ROOT / p) for p in DEFAULT_SOURCES]
new_path, ref_path = pathlib.Path(args[0]), pathlib.Path(args[1])
new = new_path.read_text()
ref = ref_path.read_text()
if appendix_only:
    ref = ref[ref.index("\\appendix"):]
corpus = set(norm(t) for t in tokens(strip(ref)))
for extra in args[2:]:
    corpus |= set(norm(t) for t in tokens(pathlib.Path(extra).read_text()))
body = strip(main_text(new))
toks = tokens(body)
missing = sorted({t for t in toks if norm(t) not in corpus and not re.fullmatch(r"[0-9]", t)})
print(f"main-text numeric tokens: {len(toks)} ({len(set(toks))} distinct)")
print(f"single digits 0-9 are exempt from lookup (turn/arm counts)")
print(f"not found in reference corpus: {len(missing)}")
for t in missing:
    for m in re.finditer(r"(?<![\w.])" + re.escape(t) + r"(?![\w])", body):
        print(f"  {t!r}: ...{body[max(0,m.start()-60):m.end()+40].replace(chr(10),' ')}...")
        break
sys.exit(1 if missing else 0)
