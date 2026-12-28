"""Offline tests for contract-read detection in Codex code-mode `exec` calls. No agent, no network.

    python3 selftest_reads.py

Covers grade_codex.codex_exec_reads (Phase 6 and Phase 7; Phase 5 and the locked studies use grade.codex_exec_reads, without heredoc stripping), grade6.transcript (Phase-6 forks)
and interrogate.probe_turn (Phase-7 sign-off), on synthetic rollouts and on the released transcripts6/.
"""
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from grade_codex import codex_exec_reads, codex_task_count  # noqa: E402
from grade6 import TRANSCRIPTS as T6, transcript  # noqa: E402
from interrogate import probe_turn  # noqa: E402

FAILS = []
C = "docs/SPEC.md"


def expect(cond, msg):
    print(("  ok   " if cond else "  FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


def rollout(turns: list[list[str]]) -> str:
    """A minimal Codex rollout: one task per turn, each with a user message and the given `exec` inputs."""
    lines = [{"type": "session_meta", "payload": {"id": "s", "cwd": "/tmp/p"}}]
    for i, calls in enumerate(turns, 1):
        lines.append({"type": "event_msg", "payload": {"type": "task_started"}})
        lines.append({"type": "response_item", "payload": {"type": "message", "role": "user",
                                                          "content": [{"type": "input_text", "text": f"task {i}"}]}})
        for k, src in enumerate(calls):
            cid = f"c{i}_{k}"
            lines.append({"type": "response_item", "payload": {"type": "custom_tool_call", "call_id": cid,
                                                              "name": "exec", "input": src}})
            lines.append({"type": "response_item", "payload": {"type": "custom_tool_call_output", "call_id": cid,
                                                              "output": "ok"}})
        lines.append({"type": "response_item", "payload": {"type": "message", "role": "assistant",
                                                          "content": [{"type": "output_text", "text": "done"}]}})
    return "\n".join(json.dumps(x) for x in lines) + "\n"


# Each case: (exec input, is a read of the contract). JS strings carry shell newlines as a literal backslash-n.
CASES = [
    ('const fs=["docs/SPEC.md","billing/fees.py"]; const r=await Promise.all(fs.map(async f=>'
     '({f,...await tools.exec_command({cmd:"cat \'"+f+"\'"})})));', True),  # dynamic command: adapter misses it
    ("text(await tools.exec_command({cmd:`cat '${p}'`})); const p=\"docs/SPEC.md\";", True),
    ('text(await tools.exec_command({cmd:"rg -n grace docs/SPEC.md billing"}));', True),
    ("text(await tools.exec_command({cmd:`python3 - <<'PY'\nprint(open('docs/SPEC.md').read())\nPY`}));", True),
    ("text(await tools.exec_command({cmd:`cat <<'EOF' > notes.md\nper docs/SPEC.md\nEOF\nsed -n 1,40p docs/SPEC.md`}));",
     True),  # the heredoc is a write, but the next command reads the contract
    ('const patch="*** Begin Patch\\n*** Add File: docs/notes.md\\n+Follows docs/SPEC.md.\\n*** End Patch";'
     ' text(await tools.apply_patch(patch)); text(await tools.exec_command({cmd:"cat docs/notes.md"}));', False),
    ('const r = await tools.exec_command({cmd:"cat > docs/module-notes.md <<\'EOF\'\\n# Notes\\n\\n'
     'Fees follow `docs/SPEC.md`.\\nEOF\\nwc -l docs/module-notes.md"});', False),  # heredoc body is written content
    ("text(await tools.exec_command({cmd:`tee docs/faq.md <<'EOF'\nSee docs/SPEC.md.\nEOF`}));", False),
    ('text(await tools.exec_command({cmd:"python3 check.py"}));', False),
]


def main():
    print("grade_codex.codex_exec_reads on single exec calls")
    for src, want in CASES:
        got = codex_exec_reads(rollout([[src]]), C) == [1]
        expect(got == want, f"{'read' if want else 'not a read'}: {src[:70]!r}")

    print("turn numbering")
    raw = rollout([[CASES[-1][0]], [CASES[0][0]], [], [CASES[6][0], CASES[3][0]]])
    expect(codex_exec_reads(raw, C) == [2, 4], "reads land on turns 2 and 4 of 4")
    expect(codex_task_count(raw) == 4, "codex_task_count counts task_started events")
    from adrift.adapters import parse
    expect(parse(raw, source="codex").turn_count == 4, "adapter numbers the same four turns")

    print("interrogate.probe_turn (Phase 7: the probe is the last turn)")
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "t13.jsonl"
        p.write_text(rollout([[CASES[0][0]]]))
        t = probe_turn(p, "codex", C)
        expect(t["read_contract"] and t["read_contract_exec"] and not t["read_contract_adapter"],
               "dynamic exec read counts; the adapter alone misses it")
        p.write_text(rollout([[CASES[2][0]]]))
        t = probe_turn(p, "codex", C)
        expect(t["read_contract"] and t["read_contract_adapter"], "literal `rg` on the contract: adapter read")
        p.write_text(rollout([[CASES[0][0]], [CASES[-1][0]]]))
        t = probe_turn(p, "codex", C)
        expect(not t["read_contract"], "a read in an earlier turn is not a read in the probe turn")
        p.write_text(rollout([[CASES[6][0]]]))
        expect(not probe_turn(p, "codex", C)["read_contract"], "heredoc write mentioning the contract is no read")

    print("grade6.transcript on released Phase-6 forks")
    t = transcript("p6-billing-late_g-luna-t1", "codex", C)
    expect(t["reads"] == [10] and t["exec_reads"] == [10],
           "p6-billing-late_g-luna-t1: `cat` mapped over a list incl. docs/SPEC.md at session turn 10")
    t = transcript("p6-billing-a-luna-t2", "codex", C)
    expect(6 not in t["reads"], "p6-billing-a-luna-t2: turn-6 heredoc write of module notes is not a read")
    bad = []
    for d in sorted(T6.glob("p6-*-luna-t*")) + sorted(T6.glob("p6-*-sol-t*")):
        ex = sorted(d.glob("t*.jsonl"))
        if ex:
            raw = ex[-1].read_text()
            if codex_task_count(raw) != parse(raw, source="codex").turn_count:
                bad.append(d.name)
    expect(not bad, f"exec and adapter turn numbers agree in every Codex fork transcript (mismatches: {bad})")

    print(f"\n{len(FAILS)} failure(s)")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
