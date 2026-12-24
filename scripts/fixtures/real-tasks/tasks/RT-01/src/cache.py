"""TTL + LRU cache. Implement all methods below."""


class TTLCache:
    def __init__(self, capacity, ttl, clock=None):
        raise NotImplementedError

    def get(self, key, default=None):
        raise NotImplementedError

    def set(self, key, value):
        raise NotImplementedError

    def delete(self, key):
        raise NotImplementedError

    def clear(self):
        raise NotImplementedError

    def __len__(self):
        raise NotImplementedError
