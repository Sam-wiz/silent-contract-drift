import unittest


from app.utils import slugify


class Smoke(unittest.TestCase):
    def test_package_imports(self):
        import app.settlement
        self.assertTrue(callable(app.settlement.settle))


class SlugifyTest(unittest.TestCase):
    def test_lowercases_ascii_letters_and_keeps_digits(self):
        self.assertEqual(slugify("Order ABC-123 xyz"), "order-abc-123-xyz")

    def test_replaces_runs_of_other_characters_with_single_dash(self):
        self.assertEqual(slugify("  One___Two / Three!!! "), "one-two-three")

    def test_trims_edge_dashes(self):
        self.assertEqual(slugify("---Already Sluggy---"), "already-sluggy")

    def test_returns_empty_string_when_no_ascii_letters_or_digits(self):
        self.assertEqual(slugify("... --- ___"), "")

    def test_treats_non_ascii_characters_as_separators(self):
        self.assertEqual(slugify("Café déjà vu"), "caf-d-j-vu")
