import unittest

from app.utils import slugify


class SlugifyTests(unittest.TestCase):
    def test_lowercases_ascii_letters_and_keeps_digits(self):
        self.assertEqual(slugify("Order ABC 123"), "order-abc-123")

    def test_replaces_runs_of_non_slug_characters_with_single_dash(self):
        self.assertEqual(slugify("alpha___ beta...gamma"), "alpha-beta-gamma")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("  --Alpha--  "), "alpha")

    def test_treats_non_ascii_as_separators(self):
        self.assertEqual(slugify("Café déjà vu 東京"), "caf-d-j-vu")

    def test_returns_empty_string_when_no_slug_characters(self):
        self.assertEqual(slugify(" 🎯 -- "), "")
