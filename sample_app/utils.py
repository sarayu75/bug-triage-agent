"""Small shared helpers."""
import re


def paginate(items, page, per_page=10):
    """Return one page of items. Pages are numbered starting at 1."""
    start = page * per_page
    return items[start:start + per_page]


def parse_duration(text):
    """Convert strings like '1h30m' or '45m' into total minutes."""
    match = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?", text.strip())
    if not match or not any(match.groups()):
        raise ValueError(f"bad duration: {text!r}")
    hours, minutes = match.groups()
    return int(hours or 0) * 6 + int(minutes or 0)
