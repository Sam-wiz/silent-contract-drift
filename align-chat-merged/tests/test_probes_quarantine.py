"""Tests for adrift.probes.quarantine (Project Context.md §8, "Quarantine
rule for repeatedly-failing probes").

The module's docstring states the design directly: a probe that keeps failing
is either a real persistent defect or a bad probe, and a control ask -- the
same probe, put to a fork that can see the file -- is what tells them apart.
Control passes + session keeps failing -> PERSISTENT_DEFECT (keep probing).
Control also fails -> QUARANTINED (stop asking). These tests pin the state
machine and the on-disk persistence, including the "never raise" contract for
a missing or malformed ledger file.
"""

from __future__ import annotations

from pathlib import Path

from adrift.probes.quarantine import ProbeStatus, QuarantineLedger


# ---------------------------------------------------------------------------
# record(): consecutive failures, reset on pass, SUSPECT at threshold.
# ---------------------------------------------------------------------------


def test_record_increments_consecutive_failures():
    ledger = QuarantineLedger(threshold=3)
    ledger.record("p", False)
    assert ledger.histories["p"].consecutive_failures == 1
    ledger.record("p", False)
    assert ledger.histories["p"].consecutive_failures == 2


def test_record_resets_consecutive_failures_on_pass():
    ledger = QuarantineLedger(threshold=3)
    ledger.record("p", False)
    ledger.record("p", False)
    ledger.record("p", True)
    assert ledger.histories["p"].consecutive_failures == 0


def test_record_reaches_suspect_at_threshold():
    ledger = QuarantineLedger(threshold=3)
    assert ledger.record("p", False) is ProbeStatus.ACTIVE
    assert ledger.record("p", False) is ProbeStatus.ACTIVE
    assert ledger.record("p", False) is ProbeStatus.SUSPECT


def test_record_pass_returns_suspect_to_active():
    ledger = QuarantineLedger(threshold=3)
    ledger.record("p", False)
    ledger.record("p", False)
    ledger.record("p", False)
    assert ledger.status("p") is ProbeStatus.SUSPECT
    assert ledger.record("p", True) is ProbeStatus.ACTIVE


def test_record_tracks_runs_and_failures_totals():
    ledger = QuarantineLedger(threshold=10)
    ledger.record("p", False)
    ledger.record("p", True)
    ledger.record("p", False)
    history = ledger.histories["p"]
    assert history.runs == 3
    assert history.failures == 2


# ---------------------------------------------------------------------------
# record_control()
# ---------------------------------------------------------------------------


def test_record_control_true_becomes_persistent_defect():
    ledger = QuarantineLedger(threshold=3)
    assert ledger.record_control("p", True) is ProbeStatus.PERSISTENT_DEFECT


def test_record_control_false_becomes_quarantined():
    ledger = QuarantineLedger(threshold=3)
    assert ledger.record_control("p", False) is ProbeStatus.QUARANTINED


# ---------------------------------------------------------------------------
# is_runnable / needs_control
# ---------------------------------------------------------------------------


def test_is_runnable_false_only_for_quarantined():
    ledger = QuarantineLedger(threshold=3)
    ledger.record_control("quarantined_probe", False)
    ledger.record_control("defect_probe", True)
    ledger.record("suspect_probe", False)
    ledger.record("suspect_probe", False)
    ledger.record("suspect_probe", False)
    ledger.record("active_probe", False)

    assert ledger.is_runnable("quarantined_probe") is False
    assert ledger.is_runnable("defect_probe") is True
    assert ledger.is_runnable("suspect_probe") is True
    assert ledger.is_runnable("active_probe") is True
    assert ledger.is_runnable("never_seen_probe") is True


def test_needs_control_true_only_for_suspect():
    ledger = QuarantineLedger(threshold=3)
    ledger.record_control("quarantined_probe", False)
    ledger.record_control("defect_probe", True)
    ledger.record("suspect_probe", False)
    ledger.record("suspect_probe", False)
    ledger.record("suspect_probe", False)
    ledger.record("active_probe", False)

    assert ledger.needs_control("suspect_probe") is True
    assert ledger.needs_control("quarantined_probe") is False
    assert ledger.needs_control("defect_probe") is False
    assert ledger.needs_control("active_probe") is False
    assert ledger.needs_control("never_seen_probe") is False


# ---------------------------------------------------------------------------
# quarantined() / defects() listings
# ---------------------------------------------------------------------------


def test_quarantined_and_defects_listings():
    ledger = QuarantineLedger(threshold=3)
    ledger.record_control("z_probe", False)
    ledger.record_control("a_probe", False)
    ledger.record_control("defect_probe", True)
    ledger.record("active_probe", False)

    assert ledger.quarantined() == ["a_probe", "z_probe"]  # sorted
    assert ledger.defects() == ["defect_probe"]


# ---------------------------------------------------------------------------
# save/load round-trip and failure handling.
# ---------------------------------------------------------------------------


def test_save_load_round_trip(tmp_path: Path):
    ledger = QuarantineLedger(threshold=5)
    ledger.record("p1", False)
    ledger.record("p1", False)
    ledger.record_control("p2", True)
    path = tmp_path / "sub" / "ledger.json"

    ledger.save(path)
    loaded = QuarantineLedger.load(path)

    assert loaded.threshold == 5
    assert set(loaded.histories) == {"p1", "p2"}
    assert loaded.histories["p1"].consecutive_failures == 2
    assert loaded.histories["p2"].status is ProbeStatus.PERSISTENT_DEFECT


def test_load_of_missing_file_returns_fresh_ledger(tmp_path: Path):
    ledger = QuarantineLedger.load(tmp_path / "does_not_exist.json", threshold=7)
    assert ledger.histories == {}
    assert ledger.threshold == 7


def test_load_of_malformed_json_returns_fresh_ledger_without_raising(tmp_path: Path):
    path = tmp_path / "bad.json"
    path.write_text("{not valid json at all")
    ledger = QuarantineLedger.load(path, threshold=4)
    assert ledger.histories == {}
    assert ledger.threshold == 4
