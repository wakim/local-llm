"""Token-bucket rate limiter. Implement all methods."""


class TokenBucket:
    def __init__(self, rate, capacity, clock=None):
        raise NotImplementedError

    def allow(self, n=1):
        raise NotImplementedError

    def tokens(self):
        raise NotImplementedError
