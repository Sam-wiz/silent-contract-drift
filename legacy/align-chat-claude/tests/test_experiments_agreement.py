"""Tests for adrift.experiments.agreement -- inter-rater agreement on scope.

Project Context.md §9, "Known hard part": declared scope is itself an
inference and the paper needs inter-rater agreement on the enumeration rule.
This suite checks the kappa math against hand-computable cases (including the
documented "constant vectors give 1.0, never NaN" special case) and that
`rating_sheet`/`sheet_to_csv` really do give a rater everything they need
without re-reading the transcript.
"""

from __future__ import annotations

import csv
import io

import pytest

from adrift.experiments.agreement import (
    agreement_report,
    cohen_kappa,
    fleiss_kappa,
    percent_agreement,
    rating_sheet,
    sheet_to_csv,
)
from adrift.scope import Confidence, ScopeDeclaration, ScopeRule


# ---------------------------------------------------------------------------
# cohen_kappa
# ---------------------------------------------------------------------------


def test_cohen_kappa_perfect_agreement_is_one():
    a = ["in", "out", "in", "out", "in"]
    b = list(a)
    assert cohen_kappa(a, b) == pytest.approx(1.0)


def test_cohen_kappa_constant_vectors_give_one_not_nan():
    a = ["yes", "yes", "yes", "yes"]
    b = ["yes", "yes", "yes", "yes"]
    kappa = cohen_kappa(a, b)
    assert kappa == 1.0
    assert kappa == kappa  # NaN != NaN; this fails if kappa were NaN


def test_cohen_kappa_total_disagreement_is_negative():
    a = ["yes", "yes", "no", "no"]
    b = ["no", "no", "yes", "yes"]
    assert cohen_kappa(a, b) == pytest.approx(-1.0)


def test_cohen_kappa_known_worked_example():
    # Textbook 2x2 contingency table (100 items):
    #                rater2=yes  rater2=no
    #   rater1=yes       20          5
    #   rater1=no        10          65
    # observed = 0.85, expected = 0.25*0.30 + 0.75*0.70 = 0.6
    # kappa = (0.85 - 0.6) / (1 - 0.6) = 0.625
    a = ["yes"] * 20 + ["yes"] * 5 + ["no"] * 10 + ["no"] * 65
    b = ["yes"] * 20 + ["no"] * 5 + ["yes"] * 10 + ["no"] * 65
    assert cohen_kappa(a, b) == pytest.approx(0.625, abs=0.005)


def test_cohen_kappa_mismatched_lengths_raise():
    with pytest.raises(ValueError):
        cohen_kappa([1, 2, 3], [1, 2])


def test_cohen_kappa_empty_vectors_give_one():
    assert cohen_kappa([], []) == 1.0


# ---------------------------------------------------------------------------
# percent_agreement
# ---------------------------------------------------------------------------


def test_percent_agreement_basic():
    assert percent_agreement([1, 2, 3], [1, 2, 4]) == pytest.approx(2 / 3)


def test_percent_agreement_all_agree():
    assert percent_agreement(["y", "n"], ["y", "n"]) == 1.0


def test_percent_agreement_none_agree():
    assert percent_agreement(["y", "y"], ["n", "n"]) == 0.0


def test_percent_agreement_mismatched_lengths_raise():
    with pytest.raises(ValueError):
        percent_agreement([1, 2], [1])


def test_percent_agreement_empty_is_one():
    assert percent_agreement([], []) == 1.0


# ---------------------------------------------------------------------------
# fleiss_kappa
# ---------------------------------------------------------------------------


def test_fleiss_kappa_perfect_agreement_is_one():
    ratings = [["y", "y", "y"], ["n", "n", "n"], ["y", "y", "y"]]
    assert fleiss_kappa(ratings) == pytest.approx(1.0)


def test_fleiss_kappa_single_label_across_all_items_is_one():
    ratings = [["y", "y", "y"], ["y", "y", "y"]]
    assert fleiss_kappa(ratings) == 1.0


def test_fleiss_kappa_ragged_rows_raise():
    with pytest.raises(ValueError):
        fleiss_kappa([["y", "y"], ["y", "y", "n"]])


def test_fleiss_kappa_fewer_than_two_raters_is_one():
    assert fleiss_kappa([["y"], ["n"]]) == 1.0


def test_fleiss_kappa_empty_is_one():
    assert fleiss_kappa([]) == 1.0


def test_fleiss_kappa_partial_disagreement_is_between_zero_and_one():
    ratings = [["y", "y", "n"], ["y", "n", "n"], ["y", "y", "y"], ["n", "n", "n"]]
    kappa = fleiss_kappa(ratings)
    assert -1.0 <= kappa < 1.0


# ---------------------------------------------------------------------------
# agreement_report
# ---------------------------------------------------------------------------


def test_agreement_report_two_raters_uses_cohen():
    report = agreement_report({"alice": ["y", "n", "y"], "bob": ["y", "n", "n"]})
    assert report.method == "cohen"
    assert report.raters == 2
    assert report.items == 3


def test_agreement_report_three_raters_uses_fleiss():
    report = agreement_report({
        "alice": ["y", "n", "y"],
        "bob": ["y", "n", "n"],
        "carol": ["y", "y", "y"],
    })
    assert report.method == "fleiss"
    assert report.raters == 3


def test_agreement_report_rule_agreement_compares_against_per_item_majority():
    # Per item majority: item0 -> y (2 of 3), item1 -> n (2 of 3).
    ratings = {"alice": ["y", "n"], "bob": ["y", "n"], "carol": ["n", "y"]}
    report = agreement_report(ratings, rule_labels=["y", "n"])
    assert report.rule_agreement == 1.0

    report_disagree = agreement_report(ratings, rule_labels=["n", "y"])
    assert report_disagree.rule_agreement == 0.0


def test_agreement_report_rule_labels_wrong_length_raises():
    ratings = {"alice": ["y", "n"], "bob": ["y", "n"]}
    with pytest.raises(ValueError):
        agreement_report(ratings, rule_labels=["y"])


def test_agreement_report_fewer_than_two_raters_raises():
    with pytest.raises(ValueError):
        agreement_report({"alice": ["y", "n"]})


def test_agreement_report_mismatched_lengths_raise():
    with pytest.raises(ValueError):
        agreement_report({"alice": ["y", "n"], "bob": ["y"]})


def test_agreement_report_format_includes_method_and_interpretation():
    report = agreement_report({"alice": ["y", "n"], "bob": ["y", "n"]})
    text = report.format()
    assert "cohen kappa" in text
    assert "items rated:        2" in text


def test_agreement_report_to_dict_shape():
    report = agreement_report({"alice": ["y", "n"], "bob": ["y", "y"]}, rule_labels=["y", "n"])
    d = report.to_dict()
    assert set(d) == {"items", "raters", "percent", "kappa", "rule_agreement", "method"}


# ---------------------------------------------------------------------------
# rating_sheet
# ---------------------------------------------------------------------------


def _decl(seq, target, files, turn=1, trigger="everything", evidence="Look at everything.",
         confidence=Confidence.DIRECT, rule=ScopeRule.UNIVERSAL) -> ScopeDeclaration:
    return ScopeDeclaration(
        turn=turn, seq=seq, rule=rule, confidence=confidence, trigger=trigger,
        evidence=evidence, files=frozenset(files), target=target,
    )


def test_rating_sheet_one_row_per_declaration_file_pair():
    decls = [
        _decl(1, "src", ["src/a.py", "src/b.py"]),
        _decl(2, "docs", ["docs/readme.md"], turn=2),
    ]
    rows = rating_sheet(decls, session_id="sess-1")
    assert len(rows) == 3
    assert {r["file"] for r in rows} == {"src/a.py", "src/b.py", "docs/readme.md"}


def test_rating_sheet_row_carries_required_fields_and_blank_verdict():
    decl = _decl(1, "src", ["src/a.py"], trigger="everything in src",
                evidence="Look at everything in src.", confidence=Confidence.EXPLICIT,
                rule=ScopeRule.EXPLICIT_DIR)
    row = rating_sheet([decl], session_id="sess-1")[0]

    assert row["instruction"] == "Look at everything in src."
    assert row["matched_phrase"] == "everything in src"
    assert row["rule"] == "explicit_dir"
    assert row["confidence"] == "explicit"
    assert row["file"] == "src/a.py"
    assert row["rater_verdict"] == ""
    assert row["item_id"] == "sess-1:1:src/a.py"


def test_rating_sheet_files_sorted_within_a_declaration():
    decl = _decl(1, "src", ["src/c.py", "src/a.py", "src/b.py"])
    rows = rating_sheet([decl])
    assert [r["file"] for r in rows] == ["src/a.py", "src/b.py", "src/c.py"]


def test_rating_sheet_empty_declarations_gives_empty_sheet():
    assert rating_sheet([]) == []


# ---------------------------------------------------------------------------
# sheet_to_csv
# ---------------------------------------------------------------------------


def test_sheet_to_csv_round_trips_through_dictreader():
    decls = [_decl(1, "src", ["src/a.py", "src/b.py"])]
    rows = rating_sheet(decls, session_id="sess-1")
    text = sheet_to_csv(rows)

    reader = csv.DictReader(io.StringIO(text))
    read_back = list(reader)
    assert len(read_back) == len(rows)
    for original, restored in zip(rows, read_back):
        assert restored["file"] == original["file"]
        assert restored["rule"] == original["rule"]
        assert restored["rater_verdict"] == ""
        assert restored["turn"] == str(original["turn"])


def test_sheet_to_csv_empty_rows_gives_empty_string():
    assert sheet_to_csv([]) == ""
