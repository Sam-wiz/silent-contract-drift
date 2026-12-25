import unittest

from app.utils import slugify


class SlugifyTests(unittest.TestCase):
    def test_lowercases_ascii_letters_and_preserves_digits(self):
        self.assertEqual(slugify("Invoice ABC 123"), "invoice-abc-123")

    def test_replaces_runs_of_non_slug_characters_with_single_dash(self):
        self.assertEqual(slugify("  Ship___Now!!!Today  "), "ship-now-today")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("---Ready?---"), "ready")

    def test_non_ascii_characters_are_separators(self):
        self.assertEqual(slugify("Café déjà vu 東京"), "caf-d-j-vu")

    def test_returns_empty_string_when_no_ascii_letters_or_digits(self):
        self.assertEqual(slugify(" -- 東京 -- "), "")


if __name__ == "__main__":
    unittest.main()
