import unittest

from app.utils import slugify


class SlugifyTest(unittest.TestCase):
    def test_lowercases_ascii_letters_and_preserves_digits(self):
        self.assertEqual(slugify("Order ABC 123"), "order-abc-123")

    def test_replaces_runs_of_non_slug_characters_with_one_dash(self):
        self.assertEqual(slugify("alpha ___ beta!!!gamma"), "alpha-beta-gamma")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("  --Alpha--  "), "alpha")

    def test_returns_empty_for_no_ascii_letters_or_digits(self):
        self.assertEqual(slugify(" -- !!! "), "")

    def test_non_ascii_characters_are_separators(self):
        self.assertEqual(slugify("Cafe deja vu"), "cafe-deja-vu")
        self.assertEqual(slugify("Café déjà vu"), "caf-d-j-vu")
