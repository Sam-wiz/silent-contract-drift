import unittest

from app.utils import slugify


class SlugifyTests(unittest.TestCase):
    def test_lowercases_ascii_letters_and_keeps_digits(self):
        self.assertEqual(slugify("Product V2 Launch"), "product-v2-launch")

    def test_replaces_runs_of_other_characters_with_one_dash(self):
        self.assertEqual(slugify("alpha  ++ beta___gamma"), "alpha-beta-gamma")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("--- Alpha Beta !!!"), "alpha-beta")

    def test_non_ascii_characters_are_separators(self):
        self.assertEqual(slugify("Café 東京 crème"), "caf-cr-me")

    def test_all_separators_returns_empty_string(self):
        self.assertEqual(slugify("!@# --"), "")
