"""Each test documents one seeded bug in sample_app (the symptom from the matching eval case)."""
import threading

import pytest

import checkout
import db
import reservations
import routes
import settings
from auth import can_edit, is_session_valid
from history import list_run_history
from inventory import low_stock, new_stock, restock
from pricing import apply_discount, total_with_tax
from utils import paginate, parse_duration


def test_restock_overwrites():
    stock = {"A-100": 3}
    assert restock(stock, "A-100", 5) == 5  # should be 8


def test_low_stock_misses_threshold():
    assert low_stock({"x": 5}, 5) == []  # should include "x"


def test_discount_returns_discount_amount():
    assert apply_discount(50, 20) == 10  # should be 40


def test_tax_rounds_per_item():
    assert total_with_tax([0.99] * 3, 0.0825) == 3.21  # invoice says 3.22


def test_viewer_can_edit_others_docs():
    assert can_edit({"id": "u2", "role": "viewer"}, {"owner": "u1"})  # should be False


def test_session_validity_inverted():
    assert is_session_valid({"expires_at": 200}, now=100) is False  # should be True


def test_pagination_skips_first_page():
    assert paginate(list(range(30)), 1, 10) == list(range(10, 20))  # should start at 0


def test_duration_hours_multiplier():
    assert parse_duration("2h") == 12  # should be 120


def test_history_runs_one_query_per_run():
    conn = db.connect()
    for run_id in range(1, 21):
        conn.execute("INSERT INTO runs VALUES (?, 'u1', ?)", (run_id, f"2026-01-{run_id:02d}"))
        conn.execute("INSERT INTO results VALUES (?, ?, 'a', 0.5)", (run_id, run_id))
    db.reset_query_count()
    history = list_run_history(conn, "u1")
    assert len(history) == 20
    assert db.query_count() == 21  # one for the runs plus one per run; should be 2


def test_seats_oversold_under_concurrency():
    reservations.reset()
    reservations.open_workshop("w", 3)
    successes = []
    barrier = threading.Barrier(10)

    def worker(i):
        barrier.wait()
        if reservations.reserve_seat("w", f"u{i}"):
            successes.append(i)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(successes) > 3  # capacity is 3; should be exactly 3


def test_checkout_keeps_stale_tax_rate():
    settings.reset()
    settings.update_setting("tax_rate", 0.08)
    assert checkout.checkout_total([100]) == 108.0
    settings.update_setting("tax_rate", 0.10)
    assert checkout.checkout_total([100]) == 108.0  # should be 110.0


def test_export_skips_ownership_check():
    routes.REPORTS.clear()
    routes.REPORTS["r1"] = {"owner": "u1", "title": "T", "body": "B"}
    other = {"id": "u2"}
    assert routes.export_report(other, "r1") == "T\n\nB"  # should raise PermissionError
    with pytest.raises(PermissionError):
        routes.get_report(other, "r1")