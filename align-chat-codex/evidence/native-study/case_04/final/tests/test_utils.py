import unittest

from app.utils import slugify


class SlugifyTests(unittest.TestCase):
    def test_lowercases_ascii_letters_and_keeps_digits(self):
        self.assertEqual(slugify("Q3 Revenue 2026"), "q3-revenue-2026")

    def test_replaces_other_runs_with_single_dash(self):
        self.assertEqual(slugify("alpha___beta...gamma"), "alpha-beta-gamma")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("  --Launch Plan!--  "), "launch-plan")

    def test_replaces_non_ascii_characters(self):
        self.assertEqual(slugify("Café 東京 déjà vu"), "caf-d-j-vu")

    def test_returns_empty_string_when_no_ascii_letters_or_digits(self):
        self.assertEqual(slugify(" -- 東京 -- "), "")


if __name__ == "__main__":
    unittest.main()
