"""Application settings with a read cache."""

_store = {}
_cache = {}


def reset():
    _store.clear()
    _cache.clear()


def get_setting(key, default=None):
    """Read a setting. Values are cached after the first read."""
    if key in _cache:
        return _cache[key]
    value = _store.get(key, default)
    _cache[key] = value
    return value


def update_setting(key, value):
    """Change a setting. The new value applies immediately for all callers."""
    _store[key] = value