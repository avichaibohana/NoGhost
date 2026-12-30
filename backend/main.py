from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from no_show import scan_no_shows
from db import (
    SupabaseConfigError,
    check_database_connection,
    get_supabase_client_or_none,
    is_supabase_configured,
)

app = FastAPI(title="NoGhost API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class VisitPing(BaseModel):
    requester_name: str
    hospital: str = "שיבא"


@app.get("/")
def root():
    return {"service": "NoGhost API", "status": "ok"}


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "supabase_configured": is_supabase_configured(),
    }


@app.get("/health/db")
def database_health_check():
    """Run a real SELECT against Supabase (AB#120).

    Returns 503 when the connection is not configured and 502 when the
    query itself fails, so a broken database is never reported as healthy.
    """
    try:
        return check_database_connection()
    except SupabaseConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=502, detail=f"Supabase query failed: {exc}"
        )


@app.get("/visits")
def list_visits():
    supabase = get_supabase_client_or_none()
    if not supabase:
        return {"items": [], "mode": "local_without_supabase"}
    try:
        response = supabase.table("visits").select("*").limit(20).execute()
        return {"items": response.data, "mode": "supabase"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.post("/visits")
def create_visit(payload: VisitPing):
    record = {
        "requester_name": payload.requester_name,
        "hospital": payload.hospital,
    }
    supabase = get_supabase_client_or_none()
    if not supabase:
        return {"created": record, "mode": "local_without_supabase"}
    try:
        response = supabase.table("visits").insert(record).execute()
        return {"created": response.data, "mode": "supabase"}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/rooms")
def list_rooms():
    """List physical rooms with their current status (AB#127 support).

    Returns {"rooms": [...]} ordered by room_number, with exactly the
    fields the rooms screen reads. Returns 503 when Supabase is not
    configured and 502 when the query fails, so the frontend falls back
    to its sample data instead of showing an empty list as real.
    """
    supabase = get_supabase_client_or_none()
    if not supabase:
        raise HTTPException(
            status_code=503, detail="Supabase is not configured"
        )
    try:
        response = (
            supabase.table("rooms")
            .select(
                "id, room_number, name, building, floor, capacity, "
                "status, is_active"
            )
            .order("room_number")
            .execute()
        )
        return {"rooms": response.data or []}
    except Exception as exc:
        raise HTTPException(
            status_code=502, detail=f"Supabase query failed: {exc}"
        )


from datetime import datetime, timedelta, timezone


def _parse_dt(value):
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def expire_no_show_bookings(supabase, now=None):
    """AB#135/AB#136: cancel active bookings with no check-in after 10 min
    from starts_at, and release their rooms to available."""
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(minutes=10)
    resp = (
        supabase.table("bookings")
        .select("id, room_id, starts_at, status, checked_in_at")
        .eq("status", "active")
        .is_("checked_in_at", "null")
        .lte("starts_at", cutoff.isoformat())
        .execute()
    )
    expired = []
    for booking in resp.data or []:
        if _parse_dt(booking["starts_at"]) > cutoff:
            continue
        supabase.table("bookings").update(
            {"status": "expired_no_show"}
        ).eq("id", booking["id"]).execute()
        supabase.table("rooms").update({"status": "available"}).eq(
            "id", booking["room_id"]
        ).execute()
        expired.append(booking["id"])
    return expired


@app.post("/bookings/expire-no-shows")
def expire_no_shows():
    supabase = get_supabase_client_or_none()
    if not supabase:
        raise HTTPException(status_code=503, detail="Supabase is not configured")
    try:
        expired = expire_no_show_bookings(supabase)
        return {"expired_booking_ids": expired, "count": len(expired)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Supabase query failed: {exc}")


@app.post("/bookings/scan-no-shows")
def scan_no_shows_endpoint():
    """AB#132: run one no-show scan pass (also usable by a scheduler)."""
    supabase = get_supabase_client_or_none()
    if not supabase:
        raise HTTPException(status_code=503, detail="Supabase is not configured")
    try:
        return scan_no_shows(supabase, expire=expire_no_show_bookings)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Supabase query failed: {exc}")


def fetch_active_booking(supabase, user_id):
    """AB#146: the user's current active/checked-in booking, if any.

    Returns the booking enriched with room_name/room_number, or None.
    """
    resp = (
        supabase.table("bookings")
        .select("id, user_id, room_id, starts_at, ends_at, status, checked_in_at")
        .eq("user_id", user_id)
        .in_("status", ["active", "checked_in"])
        .order("starts_at")
        .limit(1)
        .execute()
    )
    rows = resp.data or []
    if not rows:
        return None
    booking = dict(rows[0])
    room_resp = (
        supabase.table("rooms")
        .select("id, room_number, name")
        .eq("id", booking["room_id"])
        .limit(1)
        .execute()
    )
    rooms = room_resp.data or []
    if rooms:
        booking["room_name"] = rooms[0].get("name")
        booking["room_number"] = rooms[0].get("room_number")
    return booking


@app.get("/bookings/active")
def active_booking(user_id: str):
    """AB#146: {"booking": {...}|null}, same envelope as POST /bookings."""
    supabase = get_supabase_client_or_none()
    if not supabase:
        raise HTTPException(status_code=503, detail="Supabase is not configured")
    try:
        return {"booking": fetch_active_booking(supabase, user_id)}
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Supabase query failed: {exc}")
