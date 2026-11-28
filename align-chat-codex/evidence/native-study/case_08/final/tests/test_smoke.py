import unittest

class Smoke(unittest.TestCase):
    def test_package_imports(self):
        import app.settlement
        self.assertTrue(callable(app.settlement.settle))
