"""Check every number in the main text of paper/main.tex against reference sources.

A main-text number passes if it appears (as a token) in the reference corpus:
the frozen rc1 tex (main + appendix) plus the run-record outputs listed below.
Usage: python3 paper/tools/check_numbers.py NEW.tex REF.tex [extra sources...]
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

new = pathlib.Path(sys.argv[1]).read_text()
ref = pathlib.Path(sys.argv[2]).read_text()
corpus = set(norm(t) for t in tokens(strip(ref)))
for extra in sys.argv[3:]:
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
