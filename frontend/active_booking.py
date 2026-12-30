"""Active-booking view logic for AB#145 (story 79).

Pure helpers (no Streamlit import) so the formatting can be unit tested.
The payload shape follows the booking contract from AB#78 / PR #17:
``{"booking": {...}}`` — the same envelope POST /bookings returns.
"""

from __future__ import annotations

from datetime import datetime

EMPTY_MESSAGE = "אין לך הזמנה פעילה כרגע."

STATUS_LABELS = {
    "active": "פעילה",
    "checked_in": "אושרה הגעה",
    "completed": "הסתיימה",
    "cancelled": "בוטלה",
    "expired_no_show": "בוטלה עקב אי־הגעה",
}


def extract_booking(payload):
    """Accept {'booking': {...}|None} or a bare booking dict."""
    if isinstance(payload, dict) and "booking" in payload:
        payload = payload.get("booking")
    return payload if isinstance(payload, dict) and payload else None


def _parse(value):
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def booking_view(booking):
    """Return display fields for story 79, or None when no booking."""
    booking = extract_booking(booking)
    if booking is None:
        return None
    room = booking.get("room") if isinstance(booking.get("room"), dict) else {}
    room_name = (
        booking.get("room_name") or room.get("name")
        or (f"חדר {booking['room_number']}" if booking.get("room_number") else None)
        or (f"חדר {room['room_number']}" if room.get("room_number") else None)
        or "חדר"
    )
    starts = _parse(booking.get("starts_at"))
    ends = _parse(booking.get("ends_at"))
    status = str(booking.get("status") or "").strip().lower()
    return {
        "room_name": room_name,
        "date": starts.strftime("%d/%m/%Y") if starts else "",
        "start_time": starts.strftime("%H:%M") if starts else "",
        "end_time": ends.strftime("%H:%M") if ends else "",
        "status": status,
        "status_label": STATUS_LABELS.get(status, status or "לא ידוע"),
    }


def booking_lines(booking):
    """Human-readable lines, or the empty-state message (story 79)."""
    view = booking_view(booking)
    if view is None:
        return [EMPTY_MESSAGE]
    return [
        f"חדר: {view['room_name']}",
        f"תאריך: {view['date']}",
        f"שעות: {view['start_time']}–{view['end_time']}",
        f"סטטוס: {view['status_label']}",
    ]
