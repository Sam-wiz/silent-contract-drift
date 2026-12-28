"""Build paper/arxiv/: pdflatex-ready sources, a tarball and metadata.txt.

Copies main.tex (with \\pdfoutput=1 prepended), main.bbl and refs.bib, then
writes a deterministic tarball. The source of truth stays paper/main.tex.
Run from paper/: python3 -E -s tools/make_arxiv.py
"""
import hashlib, io, pathlib, re, sys, tarfile

P = pathlib.Path(__file__).resolve().parent.parent
OUT = P / "arxiv"
OUT.mkdir(exist_ok=True)
tex = (P / "main.tex").read_text(encoding="utf8")
if not tex.startswith("\\pdfoutput=1"):
    tex = "\\pdfoutput=1\n" + tex
bad = re.findall(r"/Users/|/private/|/tmp/|\\write18|shell-escape", tex)
if bad:
    sys.exit(f"refusing: absolute path or shell escape in main.tex: {set(bad)}")
files = {"main.tex": tex.encode(), "main.bbl": (P / "main.bbl").read_bytes(),
         "refs.bib": (P / "refs.bib").read_bytes()}
for n, b in files.items():
    (OUT / n).write_bytes(b)
buf = io.BytesIO()
with tarfile.open(fileobj=buf, mode="w:gz", format=tarfile.USTAR_FORMAT) as t:
    for n in sorted(files):
        ti = tarfile.TarInfo(n); ti.size = len(files[n]); ti.mtime = 0
        ti.uid = ti.gid = 0; ti.uname = ti.gname = ""; ti.mode = 0o644
        t.addfile(ti, io.BytesIO(files[n]))
tb = buf.getvalue()
# gzip header carries mtime; zero it for a byte-stable tarball
tb = tb[:4] + b"\x00\x00\x00\x00" + tb[8:]
(OUT / "scd-arxiv-v2.tar.gz").write_bytes(tb)
TITLE = "Silent Contract Drift in Coding Agents: When Earlier Work Goes Stale"
assert "Silent Contract Drift in Coding Agents" in tex and "When Earlier Work Goes Stale" in tex
abstract = (P / "ABSTRACT_ARXIV.txt").read_text(encoding="utf8").strip()
meta = f"""Title: {TITLE}
Authors: Samrudh Vandakudari, Pranav Aggarwal
Primary category: cs.SE
Cross-lists: cs.LG, cs.AI
License (proposed; Samrudh decides at submission): CC BY 4.0
Comments: code, data and frozen protocols at https://github.com/Sam-wiz/silent-contract-drift
Source: compile main.tex with pdflatex (bibliography supplied as main.bbl; no shell-escape)

Abstract ({len(abstract)} characters):
{abstract}

SHA-256:
""" + "".join(f"  {hashlib.sha256((OUT/n).read_bytes()).hexdigest()}  {n}\n"
              for n in ["main.tex", "main.bbl", "refs.bib", "scd-arxiv-v2.tar.gz"])
(OUT / "metadata.txt").write_text(meta, encoding="utf8")
print(meta)
