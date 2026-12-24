import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.orders import calculate_total

class TestHidden(unittest.TestCase):
    def test_validation(self):
        with self.assertRaises(ValueError): calculate_total([("a", 0, 10.0)])
        with self.assertRaises(ValueError): calculate_total([("a", -1, 10.0)])
        with self.assertRaises(ValueError): calculate_total([("a", 1.5, 10.0)])
        with self.assertRaises(ValueError): calculate_total([("a", 1, -1.0)])

    def test_discount_before_tax(self):
        # subtotal 100, 10% off -> 90, +10% tax -> 99
        self.assertEqual(calculate_total([("a", 10, 10.0)], "save10", 0.10), 99.0)

    def test_case_insensitive_coupon(self):
        self.assertEqual(calculate_total([("a", 1, 100.0)], "Vip20"), 80.0)

    def test_rounding(self):
        self.assertEqual(calculate_total([("a", 1, 10.006)], None, 0.0), 10.01)
        self.assertEqual(calculate_total([("a", 1, 33.33)], "SAVE10", 0.07), 32.1)
