"""Tiny data layer over SQLite. Counts queries so slow paths are easy to measure."""
import sqlite3

_query_count = 0


def connect():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE runs (id INTEGER PRIMARY KEY, user_id TEXT, created_at TEXT);
        CREATE TABLE results (id INTEGER PRIMARY KEY, run_id INTEGER, label TEXT, score REAL);
        """
    )
    return conn


def query_count():
    return _query_count


def reset_query_count():
    global _query_count
    _query_count = 0


def _run(conn, sql, params=()):
    global _query_count
    _query_count += 1
    return conn.execute(sql, params).fetchall()


def fetch_runs(conn, user_id):
    return _run(
        conn,
        "SELECT id, created_at FROM runs WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,),
    )


def fetch_results(conn, run_id):
    return _run(conn, "SELECT label, score FROM results WHERE run_id = ?", (run_id,))


def fetch_results_for_runs(conn, run_ids):
    """Batched lookup: results for many runs in a single query."""
    if not run_ids:
        return []
    marks = ",".join("?" for _ in run_ids)
    return _run(
        conn,
        f"SELECT run_id, label, score FROM results WHERE run_id IN ({marks})",
        tuple(run_ids),
    )