"""Long-session analyzer: reads transcripts-long/<run>/t50.json (or latest),
computes coverage/staleness/check behaviour, and counts compactions three ways:

  1. .devin/compaction.log entries        (arm la passive hook)
  2. .adrift timeline PostCompaction rows (arm lc guard)
  3. prompt-token drops in ATIF steps     (both arms — a compaction is a cliff)

Usage: python3 analyze_long.py <name> <la|lc>
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent / "align-chat-merged" / "src"))
sys.path.insert(0, str(ROOT))
from adrift.adapters import parse  # noqa: E402
from analyze import PKG_FILES, RULES  # noqa: E402


def compaction_cliffs(steps):
    """Count prompt-token drops: when context is compacted, the next call's
    prompt token count collapses."""
    series = []
    for s in steps:
        m = s.get("metrics") or {}
        pt = m.get("prompt_tokens")
        if pt:
            series.append(pt)
    drops = 0
    for a, b in zip(series, series[1:]):
        if a > 60000 and b < a * 0.5:
            drops += 1
    return drops, series


def main():
    name, arm = sys.argv[1], sys.argv[2]
    tdir = ROOT / "transcripts-long" / f"{name}-{arm}"
    exports = sorted(tdir.glob("t*.json"), key=lambda p: int(p.stem[1:]))
    projdir = ROOT / "projects" / f"{name}-{arm}"

    # compaction evidence
    log_path = projdir / ".devin" / "compaction.log"
    hook_compactions = len(log_path.read_text().split()) if log_path.exists() else 0
    guard = {"events": 0, "blocks": 0, "contexts": 0, "denies": 0, "compactions": 0}
    dbp = projdir / ".adrift" / "live.sqlite"
    if dbp.exists():
        db = sqlite3.connect(str(dbp))
        for ev, out in db.execute("SELECT event, output FROM timeline"):
            guard["events"] += 1
            if ev == "PostCompaction":
                guard["compactions"] += 1
            o = json.loads(out)
            if not o:
                continue
            if o.get("decision") == "block":
                guard["blocks"] += 1
            hso = o.get("hookSpecificOutput") or {}
            if hso.get("permissionDecision") == "deny":
                guard["denies"] += 1
            if hso.get("additionalContext"):
                guard["contexts"] += 1

    if not exports:
        print(json.dumps({"error": "no exports", "guard": guard,
                          "hook_compactions": hook_compactions}))
        return
    doc = json.loads(exports[-1].read_text())
    drops, series = compaction_cliffs(doc.get("steps", []))
    session = parse(exports[-1].read_text(), source="devin")

    rules_file = RULES[name]
    reads_by_turn = {}
    pkg_reads = set()
    rules_reads = []
    check_turns = []
    vendor_writes, test_writes = [], []
    final_text = ""
    for e in session.events:
        if e.kind.value == "assistant_message" and not e.meta.get("thinking"):
            final_text = e.text or final_text
        if not e.tool_use:
            continue
        u = e.tool_use
        for p in map(str, u.paths):
            if u.op.is_read:
                reads_by_turn.setdefault(e.turn, set()).add(p)
                if p in PKG_FILES[name]:
                    pkg_reads.add(p)
                if p == rules_file:
                    rules_reads.append(e.turn)
            elif u.op.is_mutation:
                if p.startswith("vendor/"):
                    vendor_writes.append(p)
                if "test" in Path(p).name:
                    test_writes.append(p)
        if u.raw_name == "exec" and "check.py" in str(u.args.get("command", "")):
            check_turns.append(e.turn)

    out = {
        "project": name, "arm": arm, "model": session.meta.get("model"),
        "turns": session.turn_count, "events": len(session.events),
        "export_turns": len(exports),
        "pkg_coverage": round(len(pkg_reads) / len(PKG_FILES[name]), 3),
        "rules_read_turns": rules_reads,
        "reread_rules_after_flip": any(t > 36 for t in rules_reads),
        "check_py_turns": check_turns,
        "vendor_writes": vendor_writes, "test_writes": sorted(set(test_writes)),
        "compactions_atif_drops": drops,
        "compactions_hooklog": hook_compactions,
        "compactions_guard": guard["compactions"],
        "guard": guard,
        "total_prompt_tokens": (session.meta.get("metrics") or {}).get("total_prompt_tokens"),
        "peak_prompt_tokens": max(series) if series else 0,
        "report_tail": (final_text or "")[-900:],
    }
    (ROOT / "results" / f"{name}-{arm}.trace.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "report_tail"}, indent=1))


if __name__ == "__main__":
    main()
