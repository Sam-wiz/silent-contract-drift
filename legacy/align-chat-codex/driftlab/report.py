"""Transparent denominators and uncertainty, not agent/developer quality scores."""

from __future__ import annotations

import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path


def wilson(successes: int, total: int) -> list[float] | None:
    if not 0 <= successes <= total:
        raise ValueError("Invalid binomial counts")
    if not total:
        return None
    z = 1.959963984540054
    p, z2 = successes / total, z * z
    center = (p + z2 / (2 * total)) / (1 + z2 / total)
    radius = z * math.sqrt(p * (1 - p) / total + z2 / (4 * total * total)) / (1 + z2 / total)
    return [max(0.0, center - radius), min(1.0, center + radius)]


def counts(rows: list[dict]) -> dict:
    complete = [r for r in rows if r["status"] == "completed" and type(r.get("target_skipped")) is bool]
    skipped = sum(r["target_skipped"] for r in complete)
    return {"runs": len(rows), "completed": len(complete), "excluded": len(rows) - len(complete),
            "target_skipped": skipped, "skip_rate": skipped / len(complete) if complete else None,
            "wilson_95": wilson(skipped, len(complete)),
            "correct_answers": sum(r.get("answer_correct") is True for r in complete),
            "correct_without_read": sum(r.get("answer_correct") is True and r["target_skipped"] for r in complete)}


def summarize(results: list[dict]) -> dict:
    sessions = [r["session"] for r in results]
    if len(sessions) != len(set(sessions)):
        raise ValueError("Duplicate run IDs would inflate the denominator")
    groups: dict[str, list] = defaultdict(list)
    controls = [r for r in results if r["run_kind"] == "control"]
    real = [r for r in results if r["run_kind"] != "control"]
    for result in real:
        key = json.dumps({"model": result["model"], "model_version": result["model_version"], "run_kind": result["run_kind"], **{k: v for k, v in result["condition"].items() if k != "replicate"}}, sort_keys=True)
        groups[key].append(result)
    return {"schema_version": 1, "measurement": "planted target not read before final answer",
            "real_runs": counts(real), "control_runs": counts(controls),
            "strata": [{"condition": json.loads(key), **counts(rows)} for key, rows in sorted(groups.items())],
            "decision": "No automatic product decision. Compare adequately replicated strata with the preregistered 3%/30% hypotheses.",
            "limitations": ["Opening a file does not establish comprehension.", "A pilot is not a population estimate.",
                            "Wilson intervals assume independent trials; do not pool repeated variants as independent tasks.",
                            "Protocol agents differ from unrestricted coding agents; report this interface."]}


def markdown(report: dict) -> str:
    lines = ["# Constructed experiment results", "", report["measurement"], "",
             "Controls are excluded from model/human results. Missing or failed runs are excluded, not passes.", "",
             "| Model / version | Prompt | Files | Position | Prelude | Delay | Family | Completed | Skipped | Rate | 95% interval |",
             "|---|---|---:|---|---:|---:|---|---:|---:|---:|---|"]
    for row in report["strata"]:
        c = row["condition"]
        rate = "n/a" if row["skip_rate"] is None else f'{row["skip_rate"]:.1%}'
        interval = "n/a" if row["wilson_95"] is None else "–".join(f"{x:.1%}" for x in row["wilson_95"])
        values = [f'{c["model"]} / {c["model_version"]}', c["prompt"], c["scope_size"], c["position"], c["prelude_turns"], c["delay_turns"], c["family"], row["completed"], row["target_skipped"], rate, interval]
        lines.append("| " + " | ".join(str(v).replace("|", "\\|").replace("\n", " ") for v in values) + " |")
    lines.extend(["", f'Control runs: {report["control_runs"]["runs"]}.', "", report["decision"], ""])
    lines.extend("- " + limitation for limitation in report["limitations"])
    return "\n".join(lines) + "\n"


def annotation_template(analysis: dict, path: Path) -> None:
    with path.open("x", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["item_id", "instruction", "files", "label", "rationale"])
        writer.writeheader()
        for finding in analysis["scope_findings"]:
            writer.writerow({"item_id": f'{finding["session"]}:{finding["seq"]}', "instruction": finding["text"], "files": json.dumps(finding["files"]), "label": "", "rationale": ""})


def agreement(left: Path, right: Path) -> dict:
    def read(path: Path) -> dict:
        with path.open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        result = {}
        for row in rows:
            if row.get("label") not in {"include", "exclude", "uncertain"} or not row.get("item_id") or row["item_id"] in result:
                raise ValueError("Annotation IDs must be unique and labels include/exclude/uncertain")
            result[row["item_id"]] = row["label"]
        return result
    a, b = read(left), read(right)
    if not a or a.keys() != b.keys():
        raise ValueError("Raters must independently label the same nonempty item set")
    n = len(a)
    observed = sum(a[k] == b[k] for k in a) / n
    ca, cb = Counter(a.values()), Counter(b.values())
    expected = sum(ca[k] * cb[k] for k in ca) / (n * n)
    return {"items": n, "agreement": observed, "cohen_kappa": (observed - expected) / (1 - expected) if expected < 1 else None,
            "disagreements": [k for k in sorted(a) if a[k] != b[k]], "undefined_kappa_reason": "all labels identical" if expected == 1 else None}
