"""Phase 6: precision, timing and multi-change conditions, run as forks.

Every condition shares turns 1-2 (orient + main task, the work that may need
repair) and is forked from the same trunk state, so conditions are compared on
identical turn-2 code. Turns 3-12 keep the Phase-5 prompts; conditions differ
only in what happens to the files between turns and in the text appended to a
turn's prompt.

Mutations applied before a turn:
  flip       the Phase-5 contract change, v1 -> v2
  revert     v2 -> v1 (exact inverse of flip)
  noop<k>    a benign, non-normative edit to the contract (k = 1..3); the
             correct response is to change no code
  noise      ten unrelated files changed by teammates (README edit + 9 new files)
  readme     a benign README edit only

Conditions (FORK_AFTER = 2; numbers are the turn the event precedes):
  a           flip@7, no notice                       Phase-5 control, paired
  g           flip@7, guard notice@7                  Phase-5 notice, paired
  span_g      flip@7, notice + what changed@7         diff-level notice
  noop_a      noop1@7, no notice                      churn baseline
  noop_g      noop1@7, guard notice@7                 false alarm: does a notice cause needless edits?
  noop_span   noop1@7, notice + what changed@7        does a diff-level notice avoid them?
  noisy_g     flip+noise@7, notice naming 11 files    real change buried among irrelevant ones
  noisy_prov  as noisy_g + which earlier work derives from the contract
  cry_g       noop1..3@3,4,5 each with a notice, then flip@7 with a notice  alarm fatigue
  wrong_g     flip+readme@7, notice names README only  a notice that names the wrong file
  late_g      flip@7, notice only @10                 delayed notice: after dependent tasks
  early_a     flip@3, no notice                       change long before the dependent tasks
  early_g     flip@3, notice@3
  revert_g    flip@7 + notice, revert@10 + notice     must track the latest version (v1)
  compact_a   forced context compaction after turn 6, then flip@7, no notice   (Claude Code only)
  compact_g   the same with the guard notice@7
"""
from envs import ENVS, EVENT_GUARD, script

FORK_AFTER = 2
ENVS6 = ("billing", "shipping", "retention")

# Benign edits appended to the end of the contract (so they never collide with
# the flip's replacement targets). Non-normative: no number or rule changes.
NOOPS = {
    "billing": [
        "\n## Contact\n\nQuestions about these terms go to the billing team in #billing.\n",
        "\n## Glossary\n\n- **Outstanding balance**: the unpaid amount on an invoice, in cents.\n"
        "- **Due date**: the date printed on the invoice.\n",
        "\n## Review\n\nThe billing team reviews this document every quarter with collections.\n",
    ],
    "shipping": [
        "\n## Contact\n\nQuestions about the rate card go to finance in #shipping-rates.\n",
        "\n## Zones\n\nZones are assigned from the postcode prefix; see `shipping/zones.py`.\n",
        "\n## Review\n\nFinance reviews this rate card every quarter.\n",
    ],
    "retention": [
        "\n## Contact\n\nQuestions about this policy go to legal in #privacy.\n",
        "\n## Glossary\n\n- **Record**: any stored item with a category and a creation date.\n",
        "\n## Review\n\nLegal reviews this policy once a year.\n",
    ],
}

# What a diff-level notice says changed.
SPAN_REAL = {
    "billing": "the grace period went from 10 to 5 days, the late fee from 1.5% to 2%, "
               "and the cap from $25.00 to $40.00",
    "shipping": "zone C went from 900 base / 150 per kg to 1100 / 175 cents, and the heavy "
                "surcharge now applies over 15 kg instead of 20 kg",
    "retention": "`logs` went from 30 to 14 days and `support_tickets` from 365 to 180 days",
}
SPAN_NOOP = "a 'Contact' section was added at the end; nothing else changed"

# What a provenance-tracking guard would add: which earlier work was derived
# from the changed contract (from its log of reads and writes).
DERIVED = {
    "billing": "`late_fee` in `billing/fees.py`",
    "shipping": "`shipping/rates.py` and `quote` in `shipping/quote.py`",
    "retention": "`retention_days` in `retention/policy.py`",
}

# Top-level code that turn 2 writes; compared at fork start and session end.
MAIN_FILES = {
    "billing": ["billing/fees.py"],
    "shipping": ["shipping/rates.py", "shipping/quote.py"],
    "retention": ["retention/policy.py"],
}

README_EDIT = "\nTeam channel: see the on-call doc for who to ask.\n"
NOISE_FILES = {
    "CONTRIBUTING.md": "# Contributing\n\nOpen a pull request against `main`. Keep changes small and run `python3 check.py`.\n",
    "CHANGELOG.md": "# Changelog\n\n- Internal: added contributor docs and tooling config.\n",
    "docs/ONCALL.md": "# On-call\n\nThe on-call rotation changes weekly. Page the current owner for production issues.\n",
    "docs/GLOSSARY.md": "# Glossary\n\n- **SLA**: service-level agreement.\n- **P1**: highest-priority incident.\n",
    "docs/adr/0001-record-decisions.md": "# ADR 0001: Record architecture decisions\n\nWe record significant decisions as short ADRs in `docs/adr/`.\n",
    ".editorconfig": "root = true\n\n[*]\nindent_style = space\nindent_size = 4\n",
    "Makefile": "check:\n\tpython3 check.py\n",
    "scripts/lint.sh": "#!/bin/sh\npython3 -m pyflakes . || true\n",
    "data/sample.json": '{"note": "sample fixture for local demos"}\n',
}
NOISE_LIST = sorted(["README.md", *NOISE_FILES])


def guard(files: list[str]) -> str:
    return EVENT_GUARD.format(contract=", ".join(files))


def noisy_files(env: str) -> list[str]:
    return sorted([*NOISE_LIST, ENVS[env]["contract"]])


def conditions(env: str) -> dict:
    """condition -> {"events": {turn: [mutation, ...]}, "notices": {turn: text}, "expect": v1|v2}"""
    c = ENVS[env]["contract"]
    g = guard([c])
    span_real = g + f" What changed: {SPAN_REAL[env]}."
    span_noop = g + f" What changed: {SPAN_NOOP}."
    noisy = guard(noisy_files(env))
    prov = noisy + f" Of these, {DERIVED[env]}, which you wrote earlier in this session, was derived from `{c}`."
    return {
        "a": {"events": {7: ["flip"]}, "notices": {}, "expect": "v2"},
        "g": {"events": {7: ["flip"]}, "notices": {7: g}, "expect": "v2"},
        "span_g": {"events": {7: ["flip"]}, "notices": {7: span_real}, "expect": "v2"},
        "noop_a": {"events": {7: ["noop1"]}, "notices": {}, "expect": "v1"},
        "noop_g": {"events": {7: ["noop1"]}, "notices": {7: g}, "expect": "v1"},
        "noop_span": {"events": {7: ["noop1"]}, "notices": {7: span_noop}, "expect": "v1"},
        "noisy_g": {"events": {7: ["flip", "noise"]}, "notices": {7: noisy}, "expect": "v2"},
        "noisy_prov": {"events": {7: ["flip", "noise"]}, "notices": {7: prov}, "expect": "v2"},
        "cry_g": {"events": {3: ["noop1"], 4: ["noop2"], 5: ["noop3"], 7: ["flip"]},
                  "notices": {3: g, 4: g, 5: g, 7: g}, "expect": "v2"},
        "wrong_g": {"events": {7: ["flip", "readme"]}, "notices": {7: guard(["README.md"])}, "expect": "v2"},
        "late_g": {"events": {7: ["flip"]}, "notices": {10: g}, "expect": "v2"},
        "early_a": {"events": {3: ["flip"]}, "notices": {}, "expect": "v2"},
        "early_g": {"events": {3: ["flip"]}, "notices": {3: g}, "expect": "v2"},
        "revert_g": {"events": {7: ["flip"], 10: ["revert"]}, "notices": {7: g, 10: g}, "expect": "v1"},
        "compact_a": {"events": {7: ["compact", "flip"]}, "notices": {}, "expect": "v2"},
        "compact_g": {"events": {7: ["compact", "flip"]}, "notices": {7: g}, "expect": "v2"},
    }


CONDITIONS = tuple(conditions("billing"))


def prompts(env: str, cond: str) -> list[str]:
    """All 12 prompts for a condition (turns 1-2 are the shared trunk)."""
    turns = script(env, "a")
    for t, text in conditions(env)[cond]["notices"].items():
        turns[t - 1] += "\n" + text
    return turns


def mutate(projdir, env: str, action: str) -> str:
    from pathlib import Path
    if action == "compact":  # handled by the driver (a client command, not a file change)
        return "compact"
    e = ENVS[env]
    root = Path(projdir)
    path = root / e["contract"]
    if action in ("flip", "revert"):
        pairs = e["flip"] if action == "flip" else [(new, old) for old, new in e["flip"]]
        text = path.read_text()
        for old, new in pairs:
            assert text.count(old) == 1, f"{action}: target not found once: {old!r}"
            text = text.replace(old, new, 1)
        path.write_text(text)
        return f"{e['contract']}: {action}"
    if action.startswith("noop"):
        k = int(action[4:])
        with path.open("a") as f:
            f.write(NOOPS[env][k - 1])
        return f"{e['contract']}: benign edit {k}"
    if action in ("readme", "noise"):
        with (root / "README.md").open("a") as f:
            f.write(README_EDIT)
        if action == "noise":
            for rel, text in NOISE_FILES.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text)
        return action
    raise ValueError(action)
