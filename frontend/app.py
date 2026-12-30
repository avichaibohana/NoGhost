"""NoGhost frontend.

AB#127: room list with current availability, last-updated time and
manual/auto refresh. AB#129: clear visual + textual status indicator
per room, readable on mobile, so it is obvious whether a room can be
booked right now.

Data comes from GET {BACKEND_URL}/rooms when the backend exposes it.
Until then the screen falls back to clearly-marked sample rooms so the
list and every status can be reviewed and tested.
"""

import html
import os
from datetime import datetime

import requests
import streamlit as st

from active_booking import booking_lines, booking_view
from rooms import (
    SAMPLE_ROOMS,
    count_available,
    extract_rooms,
    normalize_status,
    room_details,
    room_title,
)

BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000")

st.set_page_config(page_title="NoGhost - חדרים וזמינות", layout="wide")

# Hebrew UI: right-to-left layout with readable text on mobile.
st.markdown(
    """
    <style>
      .stApp { direction: rtl; text-align: right; }
      .room-card {
        border: 1px solid rgba(128,128,128,.45);
        border-radius: 14px;
        padding: 14px 16px;
        margin-bottom: 12px;
      }
      .room-title { font-size: 1.15rem; font-weight: 700; margin-bottom: 4px; }
      .room-details { opacity: .85; margin-bottom: 10px; }
      .status-badge {
        display: inline-block;
        border-radius: 999px;
        padding: 4px 14px;
        font-weight: 700;
        font-size: 1rem;
      }
      .room-hint { margin-top: 8px; font-weight: 600; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🏫 NoGhost - חדרים וזמינות")


def fetch_rooms():
    """Return (rooms, is_sample). Falls back to sample data on any error."""
    try:
        res = requests.get(f"{BACKEND_URL}/rooms", timeout=5)
        res.raise_for_status()
        rooms = extract_rooms(res.json())
        if rooms:
            return rooms, False
    except Exception:
        pass
    return SAMPLE_ROOMS, True


def render_room(room):
    style = normalize_status(room.get("status"), room.get("is_active", True))
    title = html.escape(room_title(room))
    details = html.escape(room_details(room))
    badge = (
        f'<span class="status-badge" style="background:{style["background"]};'
        f'color:{style["foreground"]}">{style["icon"]} {html.escape(style["label"])}</span>'
    )
    details_html = f'<div class="room-details">{details}</div>' if details else ""
    st.markdown(
        f'<div class="room-card"><div class="room-title">{title}</div>'
        f"{details_html}{badge}"
        f'<div class="room-hint">{html.escape(style["hint"])}</div></div>',
        unsafe_allow_html=True,
    )


def render_rooms():
    rooms, is_sample = fetch_rooms()
    updated_at = datetime.now().strftime("%H:%M:%S")

    col_refresh, col_auto, col_updated = st.columns([1, 1, 2])
    with col_refresh:
        if st.button("🔄 רענן עכשיו"):
            st.rerun()
    with col_auto:
        auto_refresh = st.toggle("רענון אוטומטי", value=True)
    with col_updated:
        st.caption(f"עודכן לאחרונה: {updated_at}")

    if is_sample:
        st.info(
            "מוצגים נתוני דוגמה לבדיקת המסך. כשהשרת יחשוף את רשימת "
            "החדרים, המסך יציג את הנתונים האמיתיים בלי שינוי נוסף."
        )

    st.subheader(f"פנויים לשריון כעת: {count_available(rooms)} מתוך {len(rooms)}")

    if not rooms:
        st.warning("לא נמצאו חדרים להצגה.")
        return auto_refresh

    columns = st.columns(2)
    for index, room in enumerate(rooms):
        with columns[index % 2]:
            render_room(room)
    return auto_refresh


# Auto-refresh every 30 seconds when the toggle is on (AB#127).
if hasattr(st, "fragment"):
    @st.fragment(run_every=30)
    def rooms_section():
        render_rooms()

    rooms_section()
else:  # Older Streamlit without fragments: manual refresh still works.
    render_rooms()

st.divider()
st.subheader("ההזמנה הפעילה שלי")


def fetch_active_booking(user_id):
    """AB#146: GET /bookings/active -> booking dict or None."""
    res = requests.get(
        f"{BACKEND_URL}/bookings/active",
        params={"user_id": user_id}, timeout=5,
    )
    res.raise_for_status()
    payload = res.json()
    return payload.get("booking") if isinstance(payload, dict) else None


user_id = st.text_input("מזהה משתמש", key="active_booking_user_id")
if user_id:
    try:
        active = fetch_active_booking(user_id)
    except Exception as exc:
        st.error(f"שגיאה בטעינת ההזמנה הפעילה: {exc}")
        active = None
    for line in booking_lines({"booking": active}):
        st.write(line)

st.divider()
with st.expander("בדיקת חיבור לשרת"):
    if st.button("בדוק סטטוס שרת"):
        try:
            res = requests.get(f"{BACKEND_URL}/health", timeout=5)
            res.raise_for_status()
            st.success(f"חיבור תקין: {res.json()}")
        except Exception as exc:
            st.error(f"שגיאה בחיבור לשרת: {exc}")
