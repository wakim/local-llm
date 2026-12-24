Implement `TokenBucket(rate, capacity, clock=None)` in `src/ratelimit.py`.

- `rate` is tokens refilled per second; `capacity` is the maximum number of tokens.
- `clock` defaults to `time.monotonic` and is called to get the current time.
- The bucket starts full (`capacity` tokens).
- `tokens()` returns the current token count after refilling up to `capacity`.
- `allow(n=1)` refills first, then returns True and deducts `n` tokens only if at least `n`
  are available; otherwise returns False and leaves the token count unchanged.
- `n <= 0` raises `ValueError`. Stdlib only; do not change signatures.
