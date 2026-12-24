import sys, time, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

class Clock:
    def __init__(self): self.t = 100.0
    def __call__(self): return self.t

from src.cache import TTLCache

class TestTTLCache(unittest.TestCase):
    def test_basic(self):
        c = TTLCache(3, 10)
        self.assertEqual(c.get("a"), None)
        self.assertEqual(c.get("a", 7), 7)
        c.set("a", 1)
        self.assertEqual(c.get("a"), 1)
        self.assertEqual(len(c), 1)
        self.assertTrue(c.delete("a"))
        self.assertFalse(c.delete("a"))
        self.assertEqual(len(c), 0)

    def test_ttl(self):
        clk = Clock(); c = TTLCache(3, 5, clk)
        c.set("k", "v")
        clk.t = 104.9
        self.assertEqual(c.get("k"), "v")
        clk.t = 105.0
        self.assertEqual(c.get("k", "gone"), "gone")
        self.assertEqual(len(c), 0)

    def test_lru_eviction(self):
        c = TTLCache(2, 100)
        c.set("a", 1); c.set("b", 2)
        self.assertEqual(c.get("a"), 1)
        c.set("c", 3)
        self.assertEqual(c.get("b", None), None)
        self.assertEqual(c.get("a"), 1)
        self.assertEqual(c.get("c"), 3)
        self.assertEqual(len(c), 2)

    def test_clear_and_refresh(self):
        c = TTLCache(2, 100)
        c.set("a", 1); c.set("b", 2)
        c.set("a", 10)
        c.set("c", 3)
        self.assertEqual(c.get("b", None), None)
        self.assertEqual(c.get("a"), 10)
        c.clear()
        self.assertEqual(len(c), 0)
        self.assertIsNone(c.get("a"))
