import unittest

from app.utils import slugify


class SlugifyTests(unittest.TestCase):
    def test_lowercases_ascii_words(self):
        self.assertEqual(slugify("Quarterly Report 2026"), "quarterly-report-2026")

    def test_collapses_non_alphanumeric_runs(self):
        self.assertEqual(slugify("plans___draft -- final!!"), "plans-draft-final")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("  /Launch Checklist/  "), "launch-checklist")

    def test_returns_empty_for_no_ascii_alphanumerics(self):
        self.assertEqual(slugify("!!!"), "")

    def test_treats_non_ascii_characters_as_separators(self):
        self.assertEqual(slugify("Café 東京 42"), "caf-42")
