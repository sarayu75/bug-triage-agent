"""Seat reservations for workshops."""
import audit

_seats = {}
_reservations = set()


def reset():
    _seats.clear()
    _reservations.clear()


def open_workshop(workshop_id, capacity):
    _seats[workshop_id] = capacity


def seats_left(workshop_id):
    return _seats.get(workshop_id, 0)


def reserve_seat(workshop_id, user_id):
    """Reserve one seat. Returns True on success, False if the workshop is full."""
    if _seats.get(workshop_id, 0) <= 0:
        return False
    audit.record("reserve", user_id, workshop_id)
    _seats[workshop_id] -= 1
    _reservations.add((workshop_id, user_id))
    return True


def cancel_reservation(workshop_id, user_id):
    """Release a seat. Returns False if the user had no reservation."""
    if (workshop_id, user_id) not in _reservations:
        return False
    _reservations.discard((workshop_id, user_id))
    _seats[workshop_id] += 1
    return True