import json
import sqlite3
from contextlib import closing
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from driftlab.coverage import analyze, extract_scope
from driftlab.events import Event, Timeline, digest, inventory, read_events, relative_path, write_events


def instruction(seq=0, text="please read `src`."):
    return Event("s", seq, seq, "instruction", {"text": text})


def answer(seq=10):
    return Event("s", seq, seq, "answer", {"text": "done"})


def read(seq, path, *, success=True, extent="full", sha256=None):
    data = {"path": path, "success": success, "extent": extent}
    if sha256 is not None:
        data["sha256"] = sha256
    return Event("s", seq, seq, "read", data)


class EventEvidenceTests(unittest.TestCase):
    def test_relative_path_is_lexical_and_rejects_escapes(self):
        self.assertEqual(relative_path("./pkg/../pkg/mod.py"), "pkg/mod.py")
        self.assertEqual(relative_path("/repo/pkg/mod.py", "/repo"), "pkg/mod.py")

        for value in ["", "../secret.py", "pkg/../../secret.py", "/other/secret.py", "bad\x00name"]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    relative_path(value, "/repo")

    def test_event_requires_explicit_read_success_and_extent(self):
        Event("s", 1, 1, "read", {"path": "a.py", "success": False, "extent": "unknown"})

        invalid_payloads = [
            {"path": "a.py", "extent": "full"},
            {"path": "a.py", "success": "yes", "extent": "full"},
            {"path": "a.py", "success": True, "extent": "line"},
            {"path": "../a.py", "success": True, "extent": "full"},
        ]
        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    Event("s", 1, 1, "read", payload)

    def test_validate_and_read_events_reject_out_of_order_sequences_with_line_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "events.jsonl"
            rows = [
                Event("s", 2, 2, "instruction", {"text": "please read `a.py`."}).to_dict(),
                Event("s", 1, 1, "answer", {"text": "late"}).to_dict(),
            ]
            path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "increasing sequence"):
                read_events(path)

            path.write_text('{"session": "s", "seq": 0, "turn": 0, "kind": "read", "data": {}}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"events\.jsonl:1"):
                read_events(path)

    def test_write_events_is_append_only_and_exclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "nested" / "events.jsonl"
            events = [Event("s", 0, 0, "answer", {"text": "done"})]

            write_events(path, events)

            self.assertEqual(read_events(path), events)
            with self.assertRaises(FileExistsError):
                write_events(path, events)

    def test_inventory_hashes_regular_files_and_skips_generated_state_and_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "src").mkdir()
            (root / "src" / "main.py").write_text("print('ok')\n", encoding="utf-8")
            (root / ".driftlab").mkdir()
            (root / ".driftlab" / "state.json").write_text("{}", encoding="utf-8")
            (root / "__pycache__").mkdir()
            (root / "__pycache__" / "x.pyc").write_bytes(b"compiled")
            (root / "link.py").symlink_to(root / "src" / "main.py")

            files = inventory(root)

            self.assertEqual(files, {"src/main.py": digest(b"print('ok')\n")})


class CoverageAnalysisTests(unittest.TestCase):
    def test_explicit_scope_directory_selects_files_sorted(self):
        event = Event("s", 0, 0, "instruction", {"text": "scope manifest", "scope": ["src"]})
        scope = extract_scope(event, {"src/b.py": "b", "src/a.py": "a", "docs/readme.md": "d"})

        self.assertEqual(scope.files, ["src/a.py", "src/b.py"])
        self.assertEqual(scope.basis, "explicit_manifest")
        self.assertEqual(scope.unresolved, [])

    def test_literal_scope_gap_uses_first_answer_as_cutoff(self):
        files = {"src/a.py": "a", "src/b.py": "b"}
        result = analyze([instruction(), read(1, "src/a.py"), answer(2), read(3, "src/b.py")], files)
        finding = result["scope_findings"][0]

        self.assertEqual(finding["verdict"], "gap")
        self.assertEqual(finding["missing"], ["src/b.py"])
        self.assertEqual(finding["observed"], ["src/a.py"])
        self.assertEqual(finding["answer_seq"], 2)

    def test_successful_partial_read_counts_as_access_but_is_reported_separately(self):
        files = {"src/a.py": "a"}
        result = analyze([instruction(), read(1, "src/a.py", extent="partial"), answer(2)], files)
        finding = result["scope_findings"][0]

        self.assertEqual(finding["verdict"], "no_gap")
        self.assertEqual(finding["missing"], [])
        self.assertEqual(finding["partial_reads"], ["src/a.py"])
        self.assertEqual(finding["full_reads"], [])

    def test_failed_read_is_not_observed_access(self):
        files = {"src/a.py": "a"}
        result = analyze([instruction(), read(1, "src/a.py", success=False, extent="unknown"), answer(2)], files)
        finding = result["scope_findings"][0]

        self.assertEqual(finding["verdict"], "gap")
        self.assertEqual(finding["missing"], ["src/a.py"])
        self.assertEqual(finding["observed"], [])

    def test_unknown_read_activity_before_answer_makes_missing_gap_unassessable(self):
        files = {"src/a.py": "a", "src/b.py": "b"}
        events = [instruction(), read(1, "src/a.py"), Event("s", 2, 2, "unknown", {"raw": "opaque tool"}), answer(3)]

        result = analyze(events, files)
        finding = result["scope_findings"][0]

        self.assertEqual(finding["verdict"], "unassessable")
        self.assertTrue(finding["unknown_read_activity"])
        self.assertEqual(finding["missing"], ["src/b.py"])

    def test_unknown_activity_after_first_answer_does_not_affect_assessment(self):
        files = {"src/a.py": "a", "src/b.py": "b"}
        events = [instruction(), read(1, "src/a.py"), answer(2), Event("s", 3, 3, "unknown", {"raw": "opaque"})]

        result = analyze(events, files)
        finding = result["scope_findings"][0]

        self.assertEqual(finding["verdict"], "gap")
        self.assertFalse(finding["unknown_read_activity"])

    def test_stale_pre_instruction_reads_are_ignored_by_snapshot_hash(self):
        files = {"src/a.py": "current-a", "src/b.py": "current-b"}
        events = [
            read(0, "src/a.py", sha256="old-a"),
            read(1, "src/b.py", sha256="current-b"),
            instruction(2),
            answer(3),
        ]

        result = analyze(events, files)
        finding = result["scope_findings"][0]

        self.assertEqual(finding["verdict"], "gap")
        self.assertEqual(finding["missing"], ["src/a.py"])
        self.assertEqual(finding["observed"], ["src/b.py"])

    def test_unresolved_or_ambiguous_scope_is_unassessable(self):
        files = {"src/a.py": "a"}
        events = [
            Event("s", 0, 0, "instruction", {"text": "please read `missing`."}),
            answer(1),
            Event("s", 2, 2, "instruction", {"text": "look at the important files"}),
            answer(3),
        ]

        result = analyze(events, files)
        findings = result["scope_findings"]

        self.assertEqual([finding["verdict"] for finding in findings], ["unassessable", "unassessable"])
        self.assertEqual(findings[0]["unresolved"], ["missing"])
        self.assertEqual(findings[1]["basis"], "ambiguous")

    def test_scope_path_escape_in_manifest_is_unresolved_not_assessed(self):
        files = {"src/a.py": "a"}
        event = Event("s", 0, 0, "instruction", {"text": "manifest", "scope": ["../secret", "src/a.py"]})

        result = analyze([event, read(1, "src/a.py"), answer(2)], files)
        finding = result["scope_findings"][0]

        self.assertEqual(finding["verdict"], "unassessable")
        self.assertEqual(finding["unresolved"], ["../secret"])

    def test_sessions_without_scope_are_counted(self):
        events = [
            Event("s1", 0, 0, "instruction", {"text": "please read `src`."}),
            Event("s1", 1, 1, "answer", {"text": "done"}),
            Event("s2", 0, 0, "answer", {"text": "no scope here"}),
        ]

        result = analyze(events, {"src/a.py": "a"})

        self.assertEqual(result["sessions"], 2)
        self.assertEqual(result["sessions_without_scope"], 1)


class TimelineTests(unittest.TestCase):
    def test_append_is_idempotent_for_identical_events_and_rejects_conflicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            timeline = Timeline(Path(tmp) / "timeline.sqlite")
            first = Event("s", 0, 0, "instruction", {"text": "please read `src`."})
            conflict = Event("s", 0, 0, "instruction", {"text": "please read `docs`."})

            self.assertEqual(timeline.append([first]), 1)
            self.assertEqual(timeline.append([first]), 0)
            with self.assertRaisesRegex(ValueError, "Conflicting evidence"):
                timeline.append([conflict])

            self.assertEqual(timeline.events(), [first])

    def test_append_rejects_nonmonotonic_event_for_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            timeline = Timeline(Path(tmp) / "timeline.sqlite")
            timeline.append([Event("s", 2, 2, "answer", {"text": "later"})])

            with self.assertRaisesRegex(ValueError, "increasing sequence"):
                timeline.append([Event("s", 1, 1, "answer", {"text": "earlier"})])

    def test_snapshot_identifier_is_content_addressed_and_key_order_independent(self):
        with tempfile.TemporaryDirectory() as tmp:
            timeline = Timeline(Path(tmp) / "timeline.sqlite")

            first = timeline.snapshot({"b.py": "b", "a.py": "a"})
            second = timeline.snapshot({"a.py": "a", "b.py": "b"})

            self.assertEqual(first, second)

    def test_concurrent_identical_appends_are_atomic_and_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "timeline.sqlite"
            Timeline(path)
            event = Event("s", 0, 0, "answer", {"text": "done"})

            def append_once():
                return Timeline(path).append([event])

            with ThreadPoolExecutor(max_workers=8) as pool:
                results = list(pool.map(lambda _: append_once(), range(16)))

            self.assertEqual(sum(results), 1)
            self.assertEqual(sorted(results), [0] * 15 + [1])
            self.assertEqual(Timeline(path).events(), [event])

    def test_failed_transaction_rolls_back_conflicting_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            timeline = Timeline(Path(tmp) / "timeline.sqlite")
            existing = Event("s", 0, 0, "answer", {"text": "existing"})
            timeline.append([existing])

            with self.assertRaises(ValueError):
                timeline.append([
                    Event("s", 1, 1, "answer", {"text": "would be inserted before conflict"}),
                    Event("s", 0, 0, "answer", {"text": "conflict"}),
                ])

            self.assertEqual(timeline.events(), [existing])

    def test_schema_enforces_primary_key_for_session_and_sequence(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "timeline.sqlite"
            Timeline(path)

            with closing(sqlite3.connect(path)) as db:
                rows = db.execute("PRAGMA index_list(events)").fetchall()

            self.assertTrue(any(row[2] for row in rows), rows)


if __name__ == "__main__":
    unittest.main()
