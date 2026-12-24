Implement `snapshot(root)` and `diff(left, right)` in `src/tree.py`.

- `snapshot(root)` walks `root` recursively and returns `{relative_posix_path: sha256_hex}`
  for every regular file. Skip any directory named `.git` or `__pycache__` and any file
  ending in `.pyc`. Paths are relative to `root` using `/` separators. Empty directories
  are not represented.
- `diff(left, right)` takes two snapshots and returns a dict with three sorted lists of
  paths: `"added"` (in right, not left), `"removed"` (in left, not right), and `"changed"`
  (in both with different hashes).
- Stdlib only; do not change signatures.
