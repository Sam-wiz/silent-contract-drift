"""Inter-rater agreement on declared scope.

Project Context.md §9, "Known hard part":

    "Declared scope" is itself an inference. `"look at everything in the SDK"`
    -> which files? Needs a defensible enumeration rule and, for the paper,
    inter-rater agreement.

The rule is in `adrift.scope`. This module is the other half: turning its
output into something humans can rate independently, and reporting how well
they agree with each other and with the rule.

`rating_sheet` is the point of the whole design decision to attach evidence to
every `ScopeDeclaration`. A rater sees the instruction, the phrase that fired,
and the resolved file -- everything needed to answer "should this file have
been read?" without reading the transcript.
"""

from __future__ import annotations

import csv
import io
from collections import Counter
from dataclasses import dataclass
from typing import Mapping, Sequence

from adrift.scope import ScopeDeclaration

__all__ = [
    "AgreementReport",
    "cohen_kappa",
    "fleiss_kappa",
    "percent_agreement",
    "rating_sheet",
    "sheet_to_csv",
    "agreement_report",
]


def rating_sheet(declarations: Sequence[ScopeDeclaration],
                 session_id: str = "") -> list[dict]:
    """One row per (declaration, file) for a human to adjudicate."""
    rows: list[dict] = []
    for index, decl in enumerate(declarations):
        for path in sorted(decl.files):
            rows.append({
                "session_id": session_id,
                "item_id": f"{session_id}:{decl.seq}:{path}",
                "turn": decl.turn,
                "instruction": decl.evidence,
                "matched_phrase": decl.trigger,
                "rule": decl.rule.value,
                "confidence": decl.confidence.value,
                "resolved_target": decl.target or ".",
                "file": path,
                # Left blank for the rater: "was this file in scope? y/n"
                "rater_verdict": "",
            })
    return rows


def sheet_to_csv(rows: Sequence[Mapping]) -> str:
    if not rows:
        return ""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def percent_agreement(a: Sequence, b: Sequence) -> float:
    if len(a) != len(b):
        raise ValueError("rating vectors must be the same length")
    if not a:
        return 1.0
    return sum(1 for x, y in zip(a, b) if x == y) / len(a)


def cohen_kappa(a: Sequence, b: Sequence) -> float:
    """Cohen's kappa for two raters over the same items.

    Returns 1.0 for perfect agreement on a constant vector rather than the
    undefined 0/0 the formula gives there -- two raters who both said "in
    scope" to everything agree completely, and reporting 0.0 would be a lie.
    """
    if len(a) != len(b):
        raise ValueError("rating vectors must be the same length")
    n = len(a)
    if n == 0:
        return 1.0

    observed = percent_agreement(a, b)
    counts_a = Counter(a)
    counts_b = Counter(b)
    labels = set(counts_a) | set(counts_b)
    expected = sum((counts_a[label] / n) * (counts_b[label] / n) for label in labels)

    if expected >= 1.0:
        return 1.0 if observed >= 1.0 else 0.0
    return (observed - expected) / (1 - expected)


def fleiss_kappa(ratings: Sequence[Sequence]) -> float:
    """Fleiss' kappa for any number of raters.

    `ratings` is one row per item, each row the labels that item received.
    """
    rows = [list(row) for row in ratings if row]
    if not rows:
        return 1.0
    n_raters = len(rows[0])
    if any(len(row) != n_raters for row in rows):
        raise ValueError("every item must have the same number of ratings")
    if n_raters < 2:
        return 1.0

    labels = sorted({label for row in rows for label in row}, key=str)
    if len(labels) < 2:
        return 1.0

    n_items = len(rows)
    p_i = []
    label_totals = Counter()
    for row in rows:
        counts = Counter(row)
        label_totals.update(counts)
        agreement = sum(c * (c - 1) for c in counts.values())
        p_i.append(agreement / (n_raters * (n_raters - 1)))

    p_bar = sum(p_i) / n_items
    p_e = sum((label_totals[label] / (n_items * n_raters)) ** 2 for label in labels)
    if p_e >= 1.0:
        return 1.0 if p_bar >= 1.0 else 0.0
    return (p_bar - p_e) / (1 - p_e)


@dataclass(frozen=True)
class AgreementReport:
    items: int
    raters: int
    percent: float
    kappa: float
    rule_agreement: float | None = None
    method: str = "cohen"

    def format(self) -> str:
        lines = [
            f"items rated:        {self.items}",
            f"raters:             {self.raters}",
            f"percent agreement:  {self.percent:.0%}",
            f"{self.method} kappa:       {self.kappa:.2f} ({_interpret(self.kappa)})",
        ]
        if self.rule_agreement is not None:
            lines.append(f"rule vs. majority:  {self.rule_agreement:.0%}")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {"items": self.items, "raters": self.raters, "percent": self.percent,
                "kappa": self.kappa, "rule_agreement": self.rule_agreement,
                "method": self.method}


def agreement_report(
    ratings: Mapping[str, Sequence],
    rule_labels: Sequence | None = None,
) -> AgreementReport:
    """Agreement across raters, and optionally between the rule and the majority.

    `ratings` maps rater name -> that rater's labels, in a shared item order.
    """
    names = sorted(ratings)
    if len(names) < 2:
        raise ValueError("need at least two raters")
    vectors = [list(ratings[name]) for name in names]
    length = len(vectors[0])
    if any(len(v) != length for v in vectors):
        raise ValueError("every rater must label every item")

    per_item = [[vector[i] for vector in vectors] for i in range(length)]

    if len(names) == 2:
        kappa = cohen_kappa(vectors[0], vectors[1])
        percent = percent_agreement(vectors[0], vectors[1])
        method = "cohen"
    else:
        kappa = fleiss_kappa(per_item)
        pairwise = [
            percent_agreement(vectors[i], vectors[j])
            for i in range(len(vectors)) for j in range(i + 1, len(vectors))
        ]
        percent = sum(pairwise) / len(pairwise)
        method = "fleiss"

    rule_agreement = None
    if rule_labels is not None:
        if len(rule_labels) != length:
            raise ValueError("rule labels must cover every item")
        majority = [Counter(row).most_common(1)[0][0] for row in per_item]
        rule_agreement = percent_agreement(list(rule_labels), majority)

    return AgreementReport(items=length, raters=len(names), percent=percent,
                           kappa=kappa, rule_agreement=rule_agreement, method=method)


def _interpret(kappa: float) -> str:
    # Landis & Koch bands, named rather than scored -- a kappa is a statistic
    # with a convention, not a grade for the session (§6.4).
    if kappa < 0.0:
        return "worse than chance"
    if kappa < 0.20:
        return "slight"
    if kappa < 0.40:
        return "fair"
    if kappa < 0.60:
        return "moderate"
    if kappa < 0.80:
        return "substantial"
    return "almost perfect"
