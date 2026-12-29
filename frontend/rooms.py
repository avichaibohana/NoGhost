"""Room list and visual status logic for AB#127 / AB#129.

Pure helpers (no Streamlit import) so the status mapping can be unit
tested without running the UI. The rooms table (AB#125) stores status as
one of: available, occupied, cleaning, maintenance, out_of_service.
The acceptance criteria for the visual indicator (story 70) also mention
reserved / lecture states, so those aliases are mapped too for when the
bookings data starts flowing in.
"""

from __future__ import annotations

# status key -> (Hebrew label, background, foreground, icon, can_book, hint)
STATUS_STYLES = {
    "available": ("פנוי", "#137333", "#ffffff", "🟢", True, "ניתן לשריין כעת"),
    "reserved": ("משוריין", "#b06000", "#ffffff", "🟠", False, "לא ניתן לשריין כעת"),
    "booked": ("משוריין", "#b06000", "#ffffff", "🟠", False, "לא ניתן לשריין כעת"),
    "occupied": ("תפוס", "#a50e0e", "#ffffff", "🔴", False, "לא ניתן לשריין כעת"),
    "lecture": ("תפוס בהרצאה", "#681da8", "#ffffff", "🟣", False, "לא ניתן לשריין כעת"),
    "in_lecture": ("תפוס בהרצאה", "#681da8", "#ffffff", "🟣", False, "לא ניתן לשריין כעת"),
    "cleaning": ("בניקיון", "#185abc", "#ffffff", "🔵", False, "לא ניתן לשריין כעת"),
    "maintenance": ("בתחזוקה", "#5f6368", "#ffffff", "⚪", False, "לא ניתן לשריין כעת"),
    "out_of_service": ("מושבת", "#3c4043", "#ffffff", "⚫", False, "לא ניתן לשריין כעת"),
    "disabled": ("מושבת", "#3c4043", "#ffffff", "⚫", False, "לא ניתן לשריין כעת"),
}

UNKNOWN_STYLE = ("לא ידוע", "#5f6368", "#ffffff", "⚪", False, "לא ניתן לשריין כעת")

# Shown until the backend exposes a rooms endpoint, so the screen can be
# reviewed and tested against every status. Clearly marked in the UI.
SAMPLE_ROOMS = [
    {"room_number": "101", "name": "חדר למידה א", "building": "בניין ראשי",
     "floor": 1, "capacity": 6, "status": "available", "is_active": True},
    {"room_number": "102", "name": "חדר למידה ב", "building": "בניין ראשי",
     "floor": 1, "capacity": 4, "status": "reserved", "is_active": True},
    {"room_number": "201", "name": "אולם הרצאות", "building": "בניין ראשי",
     "floor": 2, "capacity": 40, "status": "lecture", "is_active": True},
    {"room_number": "202", "name": "חדר צוות", "building": "בניין ראשי",
     "floor": 2, "capacity": 8, "status": "occupied", "is_active": True},
    {"room_number": "301", "name": "מעבדה", "building": "בניין מדעים",
     "floor": 3, "capacity": 20, "status": "cleaning", "is_active": True},
    {"room_number": "302", "name": "חדר ישיבות", "building": "בניין מדעים",
     "floor": 3, "capacity": 10, "status": "maintenance", "is_active": True},
    {"room_number": "401", "name": "חדר ישן", "building": "בניין מדעים",
     "floor": 4, "capacity": 5, "status": "out_of_service", "is_active": False},
]


def normalize_status(raw_status, is_active=True):
    """Return the display style dict for a raw room status value."""
    if is_active is False:
        label, bg, fg, icon, can_book, hint = STATUS_STYLES["out_of_service"]
    else:
        key = str(raw_status or "").strip().lower()
        label, bg, fg, icon, can_book, hint = STATUS_STYLES.get(key, UNKNOWN_STYLE)
    return {
        "label": label,
        "background": bg,
        "foreground": fg,
        "icon": icon,
        "can_book": can_book,
        "hint": hint,
    }


def extract_rooms(payload):
    """Accept a list of rooms or a {'rooms': [...]} envelope."""
    if isinstance(payload, dict):
        payload = payload.get("rooms", [])
    if not isinstance(payload, list):
        return []
    return [room for room in payload if isinstance(room, dict)]


def room_title(room):
    number = str(room.get("room_number") or "").strip()
    name = str(room.get("name") or "").strip()
    if number and name:
        return f"חדר {number} · {name}"
    if number:
        return f"חדר {number}"
    return name or "חדר ללא מספר"


def room_details(room):
    parts = []
    building = str(room.get("building") or "").strip()
    if building:
        parts.append(building)
    floor = room.get("floor")
    if floor is not None and str(floor).strip() != "":
        parts.append(f"קומה {floor}")
    capacity = room.get("capacity")
    if capacity is not None and str(capacity).strip() != "":
        parts.append(f"עד {capacity} אנשים")
    return " · ".join(parts)


def count_available(rooms):
    return sum(
        1
        for room in rooms
        if normalize_status(room.get("status"), room.get("is_active", True))["can_book"]
    )
