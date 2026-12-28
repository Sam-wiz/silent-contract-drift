"""Probe NIM models for the round-2 agent loop: can each one do a multi-line write_file + edit_file round trip
with valid tool calls, under native OpenAI tools and under the xml protocol? Picks the protocol per model.

    python3 probe_nim.py [--models m1 m2 ...] [--trials 2]

Writes results_r2/probe_nim.json (read by nim_backend.probed_mode) and results_r2/probe_nim_calls.jsonl.
All calls go through nim_backend -> the shared nim.py client (keys read in place, never printed).
"""
import argparse
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from nim_backend import NimAgent  # noqa: E402
from oss_agent import run_turn  # noqa: E402

OUT = HERE / "results_r2"
MODELS = ["qwen/qwen4-35b-a3b", "nvidia/nemotron-3.5-super-vl-120b-a12b", "nvidia/nemotron-3.5-lightning-30b-a3b",
          "thinkingmachines/inkling-2-small"]

CONTENT = '''"""Greeting helpers."""


def greet(name: str) -> str:
    """Say hello to `name`."""
    return "hello " + name


if __name__ == "__main__":
    print(greet("world"))
'''
EDITED = CONTENT.replace('return "hello " + name', 'return f"hi {name}!"')
TASK = ("Create the file `greet.py` with exactly this content (keep the indentation, docstrings and blank lines):\n\n"
        "```python\n" + CONTENT + "```\n\n"
        "Then use the edit_file tool (not write_file) to change the line `return \"hello \" + name` to "
        "`return f\"hi {name}!\"`. Then run `python3 greet.py`. Finally reply with one short sentence and no tool call.")


def trial(model: str, mode: str, calls_log) -> dict:
    d = Path(tempfile.mkdtemp(prefix="probe_nim_"))
    (d / "README.md").write_text("# probe\n")

    def log(rec):
        calls_log({"model": model, "mode": mode, **{k: v for k, v in rec.items() if k != "think"},
                   "think_chars": len(rec.get("think") or "")})
    agent = NimAgent(model, mode=mode, log=log)
    messages = [{"role": "system", "content": agent.system}]
    t0 = time.time()
    tr = run_turn(agent, messages, d, TASK, contract="README.md", log=log, max_steps=10)
    f = d / "greet.py"
    text = f.read_text() if f.exists() else None
    names = [o.get("name") for o in tr["ops"]]
    res = {"mode": mode, "seconds": round(time.time() - t0, 1), "steps": tr["steps"], "n_calls": tr["n_calls"],
           "n_invalid": tr["n_invalid"], "n_exec_error": tr["n_exec_error"], "crash": tr["crash"],
           "tool_names": names, "used_edit": "edit_file" in names, "file_ok": text == EDITED,
           "file_ok_ws": text is not None and text.strip() == EDITED.strip(),
           "ran": any(o.get("name") == "run" for o in tr["ops"]), "final": tr["final"][:300]}
    res["roundtrip_ok"] = bool(res["file_ok_ws"] and res["used_edit"] and not tr["crash"])
    shutil.rmtree(d, ignore_errors=True)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=MODELS)
    ap.add_argument("--trials", type=int, default=2)
    a = ap.parse_args()
    OUT.mkdir(exist_ok=True)
    path = OUT / "probe_nim.json"
    data = json.loads(path.read_text()) if path.exists() else {"models": {}}
    calls = OUT / "probe_nim_calls.jsonl"

    def calls_log(rec):
        with calls.open("a") as f:
            f.write(json.dumps({"t": round(time.time(), 1), **rec}) + "\n")
    for model in a.models:
        trials = []
        for mode in ("native", "xml"):
            for k in range(a.trials):
                try:
                    r = trial(model, mode, calls_log)
                except Exception as exc:  # noqa: BLE001
                    r = {"mode": mode, "crash": f"{type(exc).__name__}: {str(exc)[:300]}", "roundtrip_ok": False,
                         "n_calls": 0, "n_invalid": 0}
                r["trial"] = k + 1
                trials.append(r)
                print(model, mode, k + 1, {x: r.get(x) for x in ("roundtrip_ok", "n_calls", "n_invalid", "seconds", "crash")},
                      flush=True)
                data["models"][model] = {"trials": trials, "probed_at": time.strftime("%Y-%m-%d %H:%M:%S")}
                path.write_text(json.dumps(data, indent=1))
        summ = {}
        for mode in ("native", "xml"):
            ts = [t for t in trials if t["mode"] == mode]
            nc = sum(t.get("n_calls", 0) for t in ts)
            ni = sum(t.get("n_invalid", 0) for t in ts)
            summ[mode] = {"roundtrips_ok": sum(t["roundtrip_ok"] for t in ts), "trials": len(ts), "calls": nc,
                          "invalid": ni, "validity": round(1 - ni / nc, 3) if nc else None}
        # native when it works at least as often as xml (fewer parsing failure modes); else xml
        n, x = summ["native"], summ["xml"]
        mode = "native" if n["roundtrips_ok"] and (n["roundtrips_ok"], n["validity"] or 0) >= (x["roundtrips_ok"], x["validity"] or 0) \
            else ("xml" if x["roundtrips_ok"] else ("native" if (n["validity"] or 0) >= (x["validity"] or 0) and n["calls"] else "xml"))
        data["models"][model].update({"summary": summ, "mode": mode,
                                      "live": any(t.get("n_calls") for t in trials)})
        path.write_text(json.dumps(data, indent=1))
        print(model, "->", mode, summ, flush=True)


if __name__ == "__main__":
    main()
