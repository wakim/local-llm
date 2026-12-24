import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.logparse import parse_line, summarize

LINES = [
    "2026-03-20T12:00:00Z [INFO] started\n",
    "2026-03-20T12:00:01Z [ERROR] disk full",
    "2026-03-20T12:00:02Z [INFO] started  ",
    "2026-03-20T12:00:03Z [WARN] slow  ",
    "2026-03-20T12:00:04Z [DEBUG] tick",
    "garbage line",
    "2026-03-20T12:00:05Z [TRACE] unknown level",
    "2026-03-20T12:00:06Z [INFO] ",
]

class TestLogparse(unittest.TestCase):
    def test_parse_line(self):
        self.assertEqual(parse_line(LINES[0]), {"level": "INFO", "message": "started"})
        self.assertEqual(parse_line(LINES[1]), {"level": "ERROR", "message": "disk full"})
        self.assertIsNone(parse_line("garbage line"))
        self.assertIsNone(parse_line(LINES[6]))
        self.assertIsNone(parse_line(LINES[7]))

    def test_summarize(self):
        s = summarize(LINES)
        self.assertEqual(s["counts"], {"INFO": 2, "ERROR": 1, "WARN": 1, "DEBUG": 1})
        self.assertEqual(s["top_messages"], [("started", 2), ("disk full", 1), ("slow", 1)])

    def test_empty(self):
        self.assertEqual(summarize([]), {"counts": {}, "top_messages": []})
