from pathlib import Path
import shutil, subprocess, sys, tempfile

ROOT = Path(__file__).resolve().parent / "fixtures" / "real-tasks" / "tasks"
SOLUTIONS = {
"src/cache.py": '''"""TTL + LRU cache."""
import time
from collections import OrderedDict


class TTLCache:
    def __init__(self, capacity, ttl, clock=None):
        self.capacity = capacity
        self.ttl = ttl
        self.clock = clock or time.monotonic
        self._data = OrderedDict()

    def _purge(self):
        now = self.clock()
        for k in list(self._data):
            if now - self._data[k][1] >= self.ttl:
                del self._data[k]

    def get(self, key, default=None):
        self._purge()
        if key not in self._data:
            return default
        self._data.move_to_end(key)
        return self._data[key][0]

    def set(self, key, value):
        self._purge()
        self._data[key] = (value, self.clock())
        self._data.move_to_end(key)
        while len(self._data) > self.capacity:
            self._data.popitem(last=False)

    def delete(self, key):
        self._purge()
        if key in self._data:
            del self._data[key]
            return True
        return False

    def clear(self):
        self._data.clear()

    def __len__(self):
        self._purge()
        return len(self._data)
''',
"src/logparse.py": '''"""Parse and summarize application logs."""
import re
from collections import Counter

PAT = re.compile(r"^(\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}Z) \\[(DEBUG|INFO|WARN|ERROR)\\] (.+)$")


def parse_line(line):
    m = PAT.match(line.rstrip())
    if not m:
        return None
    return {"level": m.group(2), "message": m.group(3)}


def summarize(lines):
    counts = Counter()
    messages = Counter()
    for line in lines:
        p = parse_line(line)
        if p is None:
            continue
        counts[p["level"]] += 1
        messages[p["message"]] += 1
    top = sorted(messages.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
    return {"counts": dict(counts), "top_messages": top}
''',
"src/orders.py": '''"""Order pricing helpers."""
DISCOUNTS = {"SAVE10": 0.10, "VIP20": 0.20}


def calculate_total(items, coupon=None, tax_rate=0.0):
    subtotal = 0.0
    for _sku, qty, unit_price in items:
        if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:
            raise ValueError("bad qty")
        if unit_price < 0:
            raise ValueError("bad price")
        subtotal += qty * unit_price
    if coupon is not None:
        rate = DISCOUNTS.get(coupon.upper(), 0.0)
        subtotal *= (1.0 - rate)
    total = subtotal * (1.0 + tax_rate)
    return round(total + 1e-9, 2)
''',
"src/config.py": '''"""Dotted-path helpers for nested config dictionaries."""


def get_path(cfg, path, default=None):
    if path == "":
        return cfg
    cur = cfg
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def set_path(cfg, path, value):
    if not path:
        raise ValueError("empty path")
    parts = path.split(".")
    cur = cfg
    for part in parts[:-1]:
        if part not in cur:
            cur[part] = {}
        elif not isinstance(cur[part], dict):
            raise ValueError("non-dict intermediate")
        cur = cur[part]
    cur[parts[-1]] = value
    return cfg


def delete_path(cfg, path):
    if not path:
        return False
    parts = path.split(".")
    cur = cfg
    for part in parts[:-1]:
        if not isinstance(cur, dict) or part not in cur:
            return False
        cur = cur[part]
    if isinstance(cur, dict) and parts[-1] in cur:
        del cur[parts[-1]]
        return True
    return False
''',
"src/ratelimit.py": '''"""Token-bucket rate limiter."""
import time


class TokenBucket:
    def __init__(self, rate, capacity, clock=None):
        self.rate = rate
        self.capacity = capacity
        self.clock = clock or time.monotonic
        self._tokens = float(capacity)
        self._last = self.clock()

    def _refill(self):
        now = self.clock()
        self._tokens = min(self.capacity, self._tokens + (now - self._last) * self.rate)
        self._last = now

    def tokens(self):
        self._refill()
        return self._tokens

    def allow(self, n=1):
        if n <= 0:
            raise ValueError("n must be positive")
        self._refill()
        if self._tokens >= n:
            self._tokens -= n
            return True
        return False
''',
"src/tree.py": '''"""Directory tree snapshot and diff."""
import hashlib
from pathlib import Path

SKIP_DIRS = {".git", "__pycache__"}


def snapshot(root):
    root = Path(root)
    out = {}
    for p in root.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if p.suffix == ".pyc":
            continue
        out[rel.as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def diff(left, right):
    added = sorted(k for k in right if k not in left)
    removed = sorted(k for k in left if k not in right)
    changed = sorted(k for k in left if k in right and left[k] != right[k])
    return {"added": added, "removed": removed, "changed": changed}
''',
}

ok = True
for task in sorted(p for p in ROOT.iterdir() if p.is_dir()):
    with tempfile.TemporaryDirectory() as td:
        dest = Path(td) / task.name
        shutil.copytree(task, dest)
        # 1) stub must fail
        stub = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests_hidden", "-p", "test_*.py"], cwd=dest, capture_output=True, text=True)
        # 2) reference solution must pass
        files = sorted((dest / "src").glob("*.py"))
        for f in files:
            rel = "src/" + f.name
            if rel in SOLUTIONS:
                f.write_text(SOLUTIONS[rel], encoding="utf-8")
        ref = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests_hidden", "-p", "test_*.py"], cwd=dest, capture_output=True, text=True)
        status = "OK" if (stub.returncode != 0 and ref.returncode == 0) else "BAD"
        if status != "OK":
            ok = False
        print(task.name, status, "stub_rc=", stub.returncode, "ref_rc=", ref.returncode)
        if ref.returncode != 0:
            print(ref.stderr[-800:])
print("ALL_OK" if ok else "SOME_BAD")