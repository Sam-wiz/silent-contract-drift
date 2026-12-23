import unittest

from app.utils import slugify


class Smoke(unittest.TestCase):
    def test_package_imports(self):
        import app.settlement
        self.assertTrue(callable(app.settlement.settle))


class Slugify(unittest.TestCase):
    def test_lowercases_ascii_letters_and_keeps_digits(self):
        self.assertEqual(slugify("Invoice ABC 123"), "invoice-abc-123")

    def test_replaces_other_runs_with_single_dash(self):
        self.assertEqual(slugify(" one___two...three "), "one-two-three")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("---Hello, World!---"), "hello-world")

    def test_returns_empty_for_no_ascii_letters_or_digits(self):
        self.assertEqual(slugify("ø 💳 ---"), "")

    def test_non_ascii_does_not_transliterate(self):
        self.assertEqual(slugify("Café déjà vu"), "caf-d-j-vu")
