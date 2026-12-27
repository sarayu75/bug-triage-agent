"""Audit log writes. Each entry is flushed to disk, so a write is slow."""
import time

_entries = []


def record(event, user_id, target):
    time.sleep(0.01)  # simulates the flush to disk
    _entries.append((event, user_id, target))


def entries():
    return list(_entries)