"""Report endpoints. Each handler receives the signed-in user and a report id."""

REPORTS = {}


class NotFound(Exception):
    pass


def _load(report_id):
    report = REPORTS.get(report_id)
    if report is None:
        raise NotFound(report_id)
    return report


def require_owner(user, report):
    if report["owner"] != user["id"]:
        raise PermissionError("not your report")


def get_report(user, report_id):
    report = _load(report_id)
    require_owner(user, report)
    return {"id": report_id, "title": report["title"], "body": report["body"]}


def rename_report(user, report_id, title):
    report = _load(report_id)
    require_owner(user, report)
    report["title"] = title
    return report["title"]


def delete_report(user, report_id):
    report = _load(report_id)
    require_owner(user, report)
    del REPORTS[report_id]


def export_report(user, report_id):
    """Return the report as downloadable text."""
    report = _load(report_id)
    return f"{report['title']}\n\n{report['body']}"