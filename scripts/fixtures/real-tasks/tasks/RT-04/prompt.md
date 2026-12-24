Implement `get_path`, `set_path` and `delete_path` in `src/config.py`.

Paths are dot-separated keys into nested dictionaries, e.g. `"db.pool.size"`.
- `get_path(cfg, path, default=None)` returns the value at the path, or `default` if any
  intermediate key is missing or not a dict. Empty path returns `cfg`.
- `set_path(cfg, path, value)` creates missing intermediate dictionaries, sets the final key,
  and returns `cfg` (mutates in place). Raises `ValueError` on an empty path or if an
  intermediate value exists and is not a dict.
- `delete_path(cfg, path)` removes the final key and returns True if it existed, else False.
  Never creates intermediate dictionaries.
- Stdlib only; do not change signatures.
