Implement `TTLCache` in `src/cache.py`.

API: `TTLCache(capacity, ttl, clock=None)` where `clock` defaults to `time.monotonic`.
Methods: `get(key, default=None)`, `set(key, value)`, `delete(key)`, `clear()`, `__len__`.

Required behaviour:
- Entries expire `ttl` seconds after `set` (expired if `now - timestamp >= ttl`).
- `get` refreshes the LRU order of a live entry and returns `default` for missing or expired keys; expired entries are purged.
- `set` refreshes timestamp and LRU order; when over `capacity`, evict the least recently used live entry.
- `delete` removes a key and returns True if it was present and live, else False.
- `__len__` counts live entries only; `clear` removes everything.
- Do not change the constructor or method signatures. Keep the module stdlib-only.
