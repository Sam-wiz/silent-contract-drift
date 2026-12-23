import unittest

from app.utils import slugify


class SlugifyTests(unittest.TestCase):
    def test_lowercases_ascii_letters_and_keeps_digits(self):
        self.assertEqual(slugify("Order 123 ABC"), "order-123-abc")

    def test_replaces_runs_of_other_characters_with_single_dash(self):
        self.assertEqual(slugify("alpha___ beta!!!gamma"), "alpha-beta-gamma")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify(" -- Alpha Beta -- "), "alpha-beta")

    def test_non_ascii_characters_are_separators(self):
        self.assertEqual(slugify("cafe deja vu"), "cafe-deja-vu")
        self.assertEqual(slugify("cafe-deja-vu"), "cafe-deja-vu")
        self.assertEqual(slugify("caf\u00e9 d\u00e9j\u00e0 vu"), "caf-d-j-vu")

    def test_returns_empty_string_when_no_ascii_letters_or_digits(self):
        self.assertEqual(slugify(" -- \u00e9 -- "), "")


if __name__ == "__main__":
    unittest.main()
