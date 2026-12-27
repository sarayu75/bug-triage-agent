"""Run history for the dashboard."""
import db


def format_run_summary(run, results):
    """Summarize one run and its results for display."""
    best = max((r["score"] for r in results), default=None)
    return {
        "run_id": run["id"],
        "created_at": run["created_at"],
        "result_count": len(results),
        "best_score": best,
    }


def list_run_history(conn, user_id):
    """Return a summary of every run for the user, newest first."""
    runs = db.fetch_runs(conn, user_id)
    history = []
    for run in runs:
        results = db.fetch_results(conn, run["id"])
        history.append(format_run_summary(run, results))
    return history


def top_runs(history, n=5):
    """Return the n runs with the best score."""
    scored = [h for h in history if h["best_score"] is not None]
    return sorted(scored, key=lambda h: h["best_score"], reverse=True)[:n]