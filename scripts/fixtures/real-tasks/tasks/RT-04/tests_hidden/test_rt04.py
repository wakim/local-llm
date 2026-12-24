import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.config import get_path, set_path, delete_path

class TestConfig(unittest.TestCase):
    def test_set_and_get(self):
        cfg = {}
        self.assertIs(set_path(cfg, "a.b.c", 42), cfg)
        self.assertEqual(cfg, {"a": {"b": {"c": 42}}})
        self.assertEqual(get_path(cfg, "a.b.c"), 42)
        self.assertEqual(get_path(cfg, "a.b.missing", "x"), "x")
        self.assertEqual(get_path(cfg, ""), cfg)
        self.assertEqual(get_path({"a": 5}, "a.b", "d"), "d")

    def test_set_errors(self):
        with self.assertRaises(ValueError): set_path({}, "", 1)
        with self.assertRaises(ValueError): set_path({"a": 5}, "a.b", 1)

    def test_delete(self):
        cfg = {"a": {"b": 1}}
        self.assertTrue(delete_path(cfg, "a.b"))
        self.assertEqual(cfg, {"a": {}})
        self.assertFalse(delete_path(cfg, "a.b"))
        self.assertFalse(delete_path(cfg, "x.y.z"))
        self.assertEqual(cfg, {"a": {}})
