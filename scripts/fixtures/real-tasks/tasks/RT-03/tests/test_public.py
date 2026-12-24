import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.orders import calculate_total

class TestPublic(unittest.TestCase):
    def test_no_discount(self):
        self.assertEqual(calculate_total([("a", 2, 10.0)]), 20.0)
    def test_unknown_coupon(self):
        self.assertEqual(calculate_total([("a", 1, 100.0)], "NOPE"), 100.0)
