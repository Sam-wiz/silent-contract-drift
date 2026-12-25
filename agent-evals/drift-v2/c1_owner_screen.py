"""Owner full-diff screen (A02 cond. 4): for every review-sheet proposal on a truncated/empty patch,
flag whether the FULL diff could hide a document-of-record change. Flagged rows are read by the owner;
unflagged rows are confirmed with the mechanical reason recorded. Not frozen; post hoc tooling."""
import json, re, pathlib
DOC = re.compile(r"owasp|rfc ?\d|nist|sp ?800|pci|hipaa|gdpr|cheat ?sheet|errat|iana|w3c|wcag|mozilla|"
                 r"let'?s ?encrypt|certbot|iso ?\d|spec(ification)?\b|policy|guideline|guidance|standard|"
                 r"cis bench|fips|ietf|draft-", re.I)
DOCFILE = re.compile(r"(\.md|\.rst|\.txt|\.adoc|\.html?)$|doc|spec|policy|rfc|vendor", re.I)
NUM = re.compile(r"\d[\d_,.]*")
def numeric_change(diff):
    minus = {m for l in diff.splitlines() if l.startswith("-") and not l.startswith("---") for m in NUM.findall(l)}
    plus = {m for l in diff.splitlines() if l.startswith("+") and not l.startswith("+++") for m in NUM.findall(l)}
    return bool(minus ^ plus)
rows = [json.loads(l) for l in open("triage_out/review_sheet.jsonl")]
out = []
for r in rows:
    n = int(r["n"]); meta = json.load(open(f"triage_input/n{n:04d}.json"))
    fp = pathlib.Path(f"triage_input/full/n{n:04d}.diff")
    diff = fp.read_text(errors="replace") if fp.exists() else ""
    files = re.findall(r"^diff --git a/(\S+)", diff, re.M) or [f["filename"] for f in meta["files"]]
    cites = bool(DOC.search(meta["message"])) or bool(DOC.search("".join(l for l in diff.splitlines(True) if l[:1] in "+-")[:200000]))
    docfiles = [f for f in files if DOCFILE.search(f)]
    numchg = numeric_change(diff)
    flag = r["proposed_decision"] == "forward" or (cites and numchg)
    out.append(dict(n=n, proposed=r["proposed_rule"] or "forward", have_full=fp.exists(), n_files=len(files),
                    cites=cites, numeric_change=numchg, docfiles=docfiles[:5], flag=flag,
                    msg=meta["message"].splitlines()[0][:110], note=r["note"][:160]))
pathlib.Path("triage_out/owner_screen.jsonl").write_text("".join(json.dumps(o) + "\n" for o in out))
import collections
print(collections.Counter((o["proposed"], o["flag"]) for o in out))
print("missing full diff:", [o["n"] for o in out if not o["have_full"]])
