"""Measure the prose-contract sizes used by the drift environments (read-only).

Token counts are a chars/4 estimate; no tokenizer is installed. Writes CONTRACT_SIZES.json.
Run: python3 -E -s paper/tools/contract_sizes.py
"""
import json, pathlib, statistics, sys

TOOLS = pathlib.Path(__file__).resolve().parent
PROSE = TOOLS.parent.parent / "agent-evals" / "prose"
DRIFT = TOOLS.parent.parent / "agent-evals" / "drift-v2"
sys.path[:0] = [str(PROSE), str(DRIFT)]
import envs  # noqa: E402  frozen environment definitions, imported only to read contract text
import c4_envs, c6_envs  # noqa: E402

rows = []
for name, e in sorted(envs.ENVS.items()):
    text = e["files"].get(e.get("contract") or "", "")
    if text:
        rows.append({"env": name, "contract": e["contract"], "words": len(text.split()),
                     "chars": len(text), "tokens_est": round(len(text) / 4)})
c6 = [v for k, v in vars(c6_envs).items() if k.isupper() and isinstance(v, dict) and "contract" in v]
seen = set()
for e in c6:
    t = e["files"][e["contract"]]
    if (e["contract"], t) in seen:  # *_IND variants share the base document
        continue
    seen.add((e["contract"], t))
    rows.append({"env": "c6:" + e["contract"], "contract": e["contract"], "words": len(t.split()),
                 "chars": len(t), "tokens_est": round(len(t) / 4)})


def summary(sel):
    est = [r["tokens_est"] for r in rows if sel(r)]
    return {"n": len(est), "min": min(est), "median": statistics.median(est), "max": max(est)}


out = {"method": "chars/4",
       "all": summary(lambda r: True),
       # contracts behind the C4-C6 newer-agent studies: the four relocated prose bases plus the C6 documents
       "c4_c6": summary(lambda r: r["env"] in c4_envs.ENV_NAMES or r["env"].startswith("c6:")),
       "rows": rows}
(TOOLS / "CONTRACT_SIZES.json").write_text(json.dumps(out, indent=1) + "\n")
print({k: v for k, v in out.items() if k != "rows"})
