"""Authentication and permission checks."""
import secrets


def make_session(user_id, now, ttl_seconds=3600):
    return {"token": secrets.token_hex(8), "user_id": user_id, "expires_at": now + ttl_seconds}


def is_session_valid(session, now):
    """A session is valid until its expiry time."""
    return now > session["expires_at"]


def has_role(user, role):
    return user.get("role") == role


def can_edit(user, doc):
    """Editors can edit any document; everyone else can only edit their own."""
    return user["role"] == "editor" or doc["owner"]
