"""No-show scan building blocks (story 29).

AB#131: the query that feeds the periodic no-show scan. It returns only
bookings that are still ``active`` and have no check-in recorded, so
checked-in, cancelled, completed and already-expired bookings never
enter the scan (story 29 acceptance criteria). The actual cancellation
and room release stay in ``expire_no_show_bookings`` (AB#135/AB#136).
"""

BOOKING_FIELDS = (
    "id, user_id, room_id, starts_at, ends_at, status, checked_in_at, "
    "created_at"
)


def fetch_active_bookings_without_checkin(supabase):
    """Return active bookings with no check-in, oldest start first."""
    response = (
        supabase.table("bookings")
        .select(BOOKING_FIELDS)
        .eq("status", "active")
        .is_("checked_in_at", "null")
        .order("starts_at")
        .execute()
    )
    return response.data or []


from datetime import datetime, timedelta, timezone

NO_SHOW_GRACE = timedelta(minutes=10)


def _parse_dt(value):
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def is_overdue_no_show(booking, now=None, grace=NO_SHOW_GRACE):
    """AB#133: True when an active booking passed the 10-minute limit
    without check-in and is therefore marked for cancellation.

    The clock starts at ``starts_at`` (same rule as AB#135). Exactly at
    the limit counts as overdue, matching the ``starts_at <= now - 10m``
    cutoff in ``expire_no_show_bookings``; before it the booking stays
    active. Checked-in or non-active bookings are never overdue.
    """
    if booking.get("status") != "active":
        return False
    if booking.get("checked_in_at"):
        return False
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return _parse_dt(booking["starts_at"]) + grace <= now


def find_overdue_no_shows(bookings, now=None, grace=NO_SHOW_GRACE):
    """Filter a scanned list down to bookings marked for cancellation."""
    return [b for b in bookings if is_overdue_no_show(b, now=now, grace=grace)]


def scan_no_shows(supabase, now=None, expire=None):
    """AB#132: one periodic-scan pass over active bookings.

    Fetches active bookings without check-in (AB#131), identifies those
    past the 10-minute limit (AB#133), and hands the actual
    cancellation + room release to ``expire`` — by default
    ``expire_no_show_bookings`` from AB#135/AB#136, so the cancellation
    logic is not duplicated. Returns a summary dict.
    """
    scanned = fetch_active_bookings_without_checkin(supabase)
    overdue = find_overdue_no_shows(scanned, now=now)
    expired_ids = []
    if overdue:
        if expire is None:
            from main import expire_no_show_bookings as expire
        expired_ids = expire(supabase, now=now)
    return {
        "scanned": len(scanned),
        "overdue_booking_ids": [b["id"] for b in overdue],
        "expired_booking_ids": expired_ids,
    }


def run_periodic_scan(supabase, interval_seconds=60, iterations=None,
                      expire=None, sleep=None):
    """Run scan_no_shows every ``interval_seconds`` (story 29).

    ``iterations`` bounds the loop for tests/jobs; None runs forever.
    Returns the list of per-pass summaries.
    """
    import time
    sleep = sleep or time.sleep
    summaries = []
    while iterations is None or len(summaries) < iterations:
        summaries.append(scan_no_shows(supabase, expire=expire))
        if iterations is not None and len(summaries) >= iterations:
            break
        sleep(interval_seconds)
    return summaries
