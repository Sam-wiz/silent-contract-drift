"""Check every number in the main text of paper/main.tex against reference sources other than the main text.

    python3 paper/tools/check_numbers_main.py                  # main text vs the appendices, result files and ALLOW
    python3 paper/tools/check_numbers_main.py --tex OTHER.tex  # the same for another copy of the paper
    python3 paper/tools/check_numbers_main.py NEW.tex REF.tex [extra sources...]   # NEW's main text vs REF and extras

A main-text number (abstract to conclusion) passes if it appears, as a token, in the appendices of the same file,
in one of DEFAULT_SOURCES (result files the paper cites, and the rebuilt statistics), or in ALLOW, which lists
the main-text numbers that legitimately have no such source, each with its reason. The main text itself is never
part of the reference, so a number typed into the main text that appears nowhere else fails.

This is a presence check: it cannot tell whether a number is attached to the right claim, cohort or unit, so a
wrong number that happens to occur elsewhere (for example "2 of 30" for "1 of 30") still passes. The claim-level
checks are rebuild_stats.py (every printed p-value, read at its anchor) and, for R2-A, verify_r2a.py (table cells
in column order, counts and p-values at their anchors).

paper/tools/check_numbers.py stays byte-identical to its locked revision (it is hash-pinned); this is the
revised checker that the README and STATS_PROVENANCE.md describe.
"""
import pathlib
import re
import sys

NUM = re.compile(r"(?<![\w.])-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:\\?%)?")

ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_SOURCES = [  # result files the main text cites
    "agent-evals/prose/results/clean_rows.json", "agent-evals/prose/results/outcomes3.json",
    "agent-evals/prose/results/timely.json", "agent-evals/prose/results/stats.json",
    "agent-evals/prose/results/cluster_stats.json", "agent-evals/prose/results/owasp_summary.json",
    "agent-evals/prose/results/realedit_summary.json", "agent-evals/prose/results/summary_agy.json",
    "agent-evals/prose/results7/paired7.json", "agent-evals/prose/results_tn/summary.json",
    "agent-evals/mech/results_r2_confirm/analysis_r2a.json",
    "agent-evals/drift-v2/results/c4_main_analysis.json", "agent-evals/drift-v2/results/c4_x4_s6_analysis.json",
    "agent-evals/drift-v2/results/c4_x4_x_analysis.json", "agent-evals/drift-v2/results/c4_x4_bridge_analysis.json",
    "agent-evals/drift-v2/results/c5_analysis.json", "agent-evals/drift-v2/results/c6_analysis.json",
    "paper/tools/STATS_REBUILD.txt",
    "agent-evals/drift-v2/results/a/A_REPORT.json", "agent-evals/drift-v2/results/a/A_RECOUNT.txt",
]
# Main-text numbers with no token in the appendices or result files, and why each is legitimate.
ALLOW = {
    "0.233": "Table 5: one-sided 95% Clopper-Pearson lower bound for 12/32 (counts in c5_analysis.json)",
    "0.433": "Table 5: Clopper-Pearson lower bound for 19/32 (counts in c6_analysis.json)",
    "0.699": "Table 5: Clopper-Pearson lower bound for 27/32 (counts in c5_analysis.json)",
    "0.829": "Table 5: Clopper-Pearson lower bound for 16/16",
    "96": "sum of the four C4 pull arms, 32 + 32 + 16 + 16 (c4_main_analysis.json)",
    "104": "main-run change-timed reminder sessions that repaired (105 re-read, one Generic-note failure; clean_rows.json)",
    "107": "sum of the control rows of the By-end column of the timing table (appendix)",
    "148": "116 constructed + 12 bottle_limits + 20 real-edit notice sessions that repaired",
    "149": "117 + 12 + 20 notice sessions",
    "679": "stale-unaware Claude Code sign-off replies with a recorded read (prose/analysis7.py load())",
    "1.9": "mantissa of the C4 one-sided p (1.9e-9), checked at its anchor by rebuild_stats.py block [4]",
    "3.7": "mantissa of the C4 two-sided p (3.7e-9), checked at its anchor by rebuild_stats.py block [4]",
    "4,700": "length of the vendored bottle.py (4,700 lines), a property of the upstream file",
    "200": "approximate contract length in tokens (about 200), a description",
    "435": "cited from the related-work paper (37% of 435 reports), not a result of this paper",
    "128": "number of commit subjects the C6 agent sees (C6 design; drift-v2/c6_envs.py), a design constant",
    "22,411": "C0 first-stage (M1) candidate commits; drift-v2/C0_RUN_NOTES.md and c0/FUNNEL.md (commit 67121eae)",
    "157": "C0 mined repositories (80 tier A, 77 tier B); drift-v2/C0_RUN_NOTES.md (commit 67121eae)",
}


def strip(tex):
    tex = re.sub(r"(?<!\\)%.*", "", tex)                       # comments
    tex = re.sub(r"\\(label|ref|cite[tp]?|eqref|url|href|includegraphics|input|usepackage|documentclass|bibliography\w*|hypersetup|begin|end)\*?(\[[^\]]*\])?\{[^}]*\}", " ", tex)
    tex = re.sub(r"\\(vspace|hspace|setlength|addplot|pgfplotsset)\*?\{[^}]*\}", " ", tex)
    tex = re.sub(r"\[[0-9.]+(pt|em|ex|cm|in|mm)\]", " ", tex)
    tex = re.sub(r"[0-9.]+(pt|em|ex|cm|in|mm|\\(text|line|column)width)\b", " ", tex)
    tex = re.sub(r"\\times\s*10\^\{-?\d+\}|10\^\{-?\d+\}", " ", tex)  # exponents of p-values (rebuild_stats.py)
    tex = tex.replace("--", " ")                                # TeX ranges: 0.81--0.93 is two numbers
    return tex


def main_text(tex):
    return tex[tex.index(r"\begin{document}"):tex.index(r"\bibliography{")]


def appendix(tex):
    return tex[tex.index(r"\appendix"):]


def tokens(text):
    return [m.group(0).replace("\\%", "%").rstrip("%") for m in NUM.finditer(text)]


def norm(t):
    return t.replace(",", "").lstrip("-")


def main():
    argv = [a for a in sys.argv[1:] if a != "--appendix"]  # --appendix is the default now; kept as an alias
    if "--tex" in argv:
        i = argv.index("--tex")
        argv = [argv[i + 1]] + argv[:i] + argv[i + 2:]
    allow = {}
    if len(argv) >= 2:   # explicit mode: NEW REF [extras]
        new = pathlib.Path(argv[0]).read_text()
        refs = [pathlib.Path(argv[1]).read_text()]
        if pathlib.Path(argv[1]).resolve() == pathlib.Path(argv[0]).resolve():
            refs = [appendix(refs[0])]
        refs += [pathlib.Path(x).read_text() for x in argv[2:]]
        ref_tex = refs[0]
    else:
        new = pathlib.Path(argv[0] if argv else ROOT / "paper/main.tex").read_text()
        ref_tex = appendix(new)
        refs = [(ROOT / p).read_text() for p in DEFAULT_SOURCES]
        allow = ALLOW
    corpus = {norm(t) for t in tokens(strip(ref_tex))}
    for r in refs[1:] if len(argv) >= 2 else refs:
        corpus |= {norm(t) for t in tokens(r)}
    corpus |= {norm(t) for t in allow}
    body = strip(main_text(new))
    toks = tokens(body)
    missing = sorted({t for t in toks if norm(t) not in corpus and not re.fullmatch(r"-?[0-9]", t)})
    print(f"main-text numeric tokens: {len(toks)} ({len(set(toks))} distinct); reference: appendices"
          + (f", {len(DEFAULT_SOURCES)} result files and {len(allow)} allow-listed tokens" if allow else " and extras"))
    print("single digits 0-9 are exempt from lookup (turn/arm counts)")
    used = sorted(t for t in allow if any(norm(x) == norm(t) for x in toks))
    for t in used:
        print(f"  allowed {t!r}: {allow[t]}")
    stale = sorted(set(allow) - set(used))
    if stale:
        print(f"allow-list entries no longer in the main text (remove them): {stale}")
    print(f"not found in reference corpus: {len(missing)}")
    for t in missing:
        for m in re.finditer(r"(?<![\w.])" + re.escape(t) + r"(?![\w])", body):
            print(f"  {t!r}: ...{body[max(0, m.start() - 60):m.end() + 40].replace(chr(10), ' ')}...")
            break
    return 1 if missing or stale else 0


if __name__ == "__main__":
    sys.exit(main())
