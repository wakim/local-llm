import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.ratelimit import TokenBucket

class Clock:
    def __init__(self): self.t = 0.0
    def __call__(self): return self.t

class TestBucket(unittest.TestCase):
    def test_initial_and_deduct(self):
        clk = Clock(); b = TokenBucket(2.0, 5, clk)
        self.assertEqual(b.tokens(), 5)
        self.assertTrue(b.allow(3))
        self.assertEqual(b.tokens(), 2)
        self.assertFalse(b.allow(3))
        self.assertEqual(b.tokens(), 2)

    def test_refill_and_clamp(self):
        clk = Clock(); b = TokenBucket(2.0, 5, clk)
        self.assertTrue(b.allow(5))
        self.assertEqual(b.tokens(), 0)
        clk.t = 1.5
        self.assertEqual(b.tokens(), 3.0)
        clk.t = 10.0
        self.assertEqual(b.tokens(), 5.0)
        self.assertTrue(b.allow(4))
        self.assertEqual(b.tokens(), 1.0)

    def test_invalid(self):
        b = TokenBucket(1.0, 2)
        with self.assertRaises(ValueError): b.allow(0)
        with self.assertRaises(ValueError): b.allow(-1)
