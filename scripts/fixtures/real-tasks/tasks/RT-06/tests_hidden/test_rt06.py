import hashlib, shutil, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.tree import snapshot, diff

def h(data): return hashlib.sha256(data).hexdigest()

class TestTree(unittest.TestCase):
    def setUp(self):
        self.a = Path(tempfile.mkdtemp())
        self.b = Path(tempfile.mkdtemp())
        (self.a / "sub").mkdir()
        (self.a / ".git").mkdir()
        (self.a / "__pycache__").mkdir()
        (self.a / "sub" / "f.txt").write_bytes(b"hello")
        (self.a / ".git" / "config").write_bytes(b"secret")
        (self.a / "__pycache__" / "x.pyc").write_bytes(b"bytecode")
        (self.a / "skip.pyc").write_bytes(b"bytecode")
        shutil.copytree(self.a, self.b, dirs_exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.a); shutil.rmtree(self.b)

    def test_snapshot(self):
        self.assertEqual(snapshot(self.a), {"sub/f.txt": h(b"hello")})

    def test_diff(self):
        (self.b / "sub" / "f.txt").write_bytes(b"world")
        (self.b / "new.txt").write_bytes(b"new")
        (self.a / "old.txt").write_bytes(b"old")
        self.assertEqual(diff(snapshot(self.a), snapshot(self.b)), {
            "added": ["new.txt"],
            "removed": ["old.txt"],
            "changed": ["sub/f.txt"],
        })
