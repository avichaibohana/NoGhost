"""Verify the bookings table and its relations end to end (AB#124).

Usage:
    python scripts/check_bookings_table.py

Creates a throwaway test user and room, inserts a booking for them,
retrieves it, verifies that an overlapping active booking for the same
room is rejected and that a booking with a non-existent user is rejected
(foreign key), then deletes everything. This covers the story 89
acceptance criterion "the active reservations table exists and is
connected to the users and rooms tables via valid foreign keys".

Requires SUPABASE_URL and SUPABASE_KEY in the environment or a local .env
file. Because Row Level Security is enabled with no public policies, the
key must be the backend service-role key; the anon key will be denied.
Never commit real keys to Git.
"""
import datetime
import pathlib
import sys
import uuid

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "backend"))

from db import SupabaseConfigError, get_supabase_client  # noqa: E402


def main() -> int:
    try:
        supabase = get_supabase_client()
    except SupabaseConfigError as exc:
        print(f"Supabase is not configured: {exc}")
        return 1

    suffix = uuid.uuid4().hex[:8]
    starts_at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=1)
    ends_at = starts_at + datetime.timedelta(hours=1)

    user_id = room_id = booking_id = None
    try:
        user = supabase.table("users").insert({
            "full_name": "בדיקת מערכת",
            "email": f"check-{suffix}@example.com",
            # Not a real credential: a placeholder hash for a deleted test row.
            "password_hash": "test-only-not-a-real-hash",
        }).execute()
        assert user.data, "test user insert returned no rows"
        user_id = user.data[0]["id"]

        room = supabase.table("rooms").insert({
            "room_number": f"TEST-{suffix}",
            "capacity": 4,
        }).execute()
        assert room.data, "test room insert returned no rows"
        room_id = room.data[0]["id"]

        booking = supabase.table("bookings").insert({
            "user_id": user_id,
            "room_id": room_id,
            "starts_at": starts_at.isoformat(),
            "ends_at": ends_at.isoformat(),
        }).execute()
        assert booking.data, "booking insert returned no rows"
        booking_id = booking.data[0]["id"]
        assert booking.data[0]["status"] == "active", "default status is not active"
        print(f"Inserted booking {booking_id} for test user and room")

        fetched = (
            supabase.table("bookings")
            .select("id, user_id, room_id, status, checked_in_at")
            .eq("id", booking_id)
            .single()
            .execute()
        )
        assert fetched.data["user_id"] == user_id, "booking user_id does not match"
        assert fetched.data["room_id"] == room_id, "booking room_id does not match"
        assert fetched.data["checked_in_at"] is None, "checked_in_at should start empty"
        print("Retrieved booking with valid user and room relations")

        # An overlapping active booking for the same room must be rejected.
        try:
            supabase.table("bookings").insert({
                "user_id": user_id,
                "room_id": room_id,
                "starts_at": (starts_at + datetime.timedelta(minutes=30)).isoformat(),
                "ends_at": (ends_at + datetime.timedelta(minutes=30)).isoformat(),
            }).execute()
        except Exception:
            print("Overlapping booking correctly rejected")
        else:
            print("Bookings table check failed: overlapping booking was accepted")
            return 1

        # A booking for a non-existent user must be rejected (foreign key).
        try:
            supabase.table("bookings").insert({
                "user_id": str(uuid.uuid4()),
                "room_id": room_id,
                "starts_at": (starts_at + datetime.timedelta(days=1)).isoformat(),
                "ends_at": (ends_at + datetime.timedelta(days=1)).isoformat(),
            }).execute()
        except Exception:
            print("Booking with non-existent user correctly rejected")
        else:
            print("Bookings table check failed: invalid user_id was accepted")
            return 1
    except Exception as exc:
        print(f"Bookings table check failed: {exc}")
        print(
            "Check that the users, rooms and bookings migrations were applied "
            "and that SUPABASE_KEY is the backend service-role key "
            "(RLS denies the anon key)."
        )
        return 1
    finally:
        if booking_id is not None:
            supabase.table("bookings").delete().eq("id", booking_id).execute()
        if room_id is not None:
            supabase.table("rooms").delete().eq("id", room_id).execute()
        if user_id is not None:
            supabase.table("users").delete().eq("id", user_id).execute()
        print("Test booking, room and user deleted")

    print("Bookings table check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
