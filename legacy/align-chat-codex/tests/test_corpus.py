import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from driftlab.corpus import analyze_corpus, fetch_blob
from driftlab.events import digest


class CorpusTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.cache = self.root / "cache"
        self.cache.mkdir()

    def artifact(self, document):
        data = json.dumps(document).encode()
        sha = digest(data)
        (self.cache / sha).write_bytes(data)
        return {"url": "https://example.invalid/" + sha, "sha256": sha}

    def manifest(self, prompt="Read `sdk`.", base="abc"):
        entry = {"instance_id": "task", "root": "/repo",
                 "task": self.artifact({"instance_id": "task", "problem_statement": prompt, "patch": "gold", "base_commit": "abc"}),
                 "snapshot": self.artifact({"base_commit": base, "files": {"sdk/a.py": "hash", "sdk/b.py": "hash"}}),
                 "trajectory": self.artifact({"trajectory": [{"action": "open sdk/a.py", "observation": "[File: /repo/sdk/a.py (1 lines total)]\n1:content"}, {"action": "submit", "observation": ""}]})}
        path = self.root / "manifest.json"
        path.write_text(json.dumps({"schema_version": 1, "instances": [entry], "sampling": "test fixture"}))
        return path

    def test_offline_corpus_verifies_gold_base_and_coverage(self):
        manifest = self.manifest()
        with patch("socket.socket", side_effect=AssertionError("network forbidden")):
            report = analyze_corpus(manifest, self.cache, self.root / "out")
        self.assertEqual(report["observed_gap_rate"], 1)
        self.assertFalse(report["reports"][0]["gold_patch_used_as_scope"])

    def test_no_scope_is_not_zero_skipping(self):
        report = analyze_corpus(self.manifest("Fix the bug."), self.cache, self.root / "out")
        self.assertIsNone(report["observed_gap_rate"])
        self.assertEqual(report["sessions_without_scope"], 1)

    def test_historical_snapshot_mismatch_fails(self):
        with self.assertRaisesRegex(ValueError, "base commit"):
            analyze_corpus(self.manifest(base="wrong"), self.cache, self.root / "out")

    def test_corrupt_cache_fails_before_creating_report(self):
        manifest = self.manifest()
        entry = json.loads(manifest.read_text())["instances"][0]
        (self.cache / entry["task"]["sha256"]).write_text("tampered")
        with self.assertRaisesRegex(ValueError, "Integrity"):
            analyze_corpus(manifest, self.cache, self.root / "out")
        self.assertFalse((self.root / "out").exists())

    def test_fetch_cache_is_offline_and_hash_checked(self):
        artifact = self.artifact({"x": 1})
        with patch("driftlab.corpus.urlopen", side_effect=AssertionError("network forbidden")):
            self.assertEqual(fetch_blob(artifact["url"], artifact["sha256"], self.cache).name, artifact["sha256"])
        with self.assertRaises(ValueError):
            fetch_blob("http://example.invalid", artifact["sha256"], self.cache)
        with self.assertRaises(ValueError):
            fetch_blob("https://example.invalid", "../escape", self.cache)

    def test_fetch_rejects_oversize_hash_mismatch_and_downgrade(self):
        class Response:
            url = "https://example.invalid"
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def read(self, size): return b"payload"[:size]
        with patch("driftlab.corpus.urlopen", return_value=Response()):
            with self.assertRaises(ValueError):
                fetch_blob("https://example.invalid", "0" * 64, self.cache)
            with self.assertRaises(ValueError):
                fetch_blob("https://example.invalid", digest(b"payload"), self.cache, max_bytes=2)
        response = Response()
        response.url = "http://example.invalid"
        with patch("driftlab.corpus.urlopen", return_value=response), self.assertRaises(ValueError):
            fetch_blob("https://example.invalid", digest(b"payload"), self.cache)


if __name__ == "__main__":
    unittest.main()
