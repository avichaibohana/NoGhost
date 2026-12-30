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
