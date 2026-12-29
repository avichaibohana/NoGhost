"""Verify the physical rooms table end to end (AB#125, AB#126).

Usage:
    python scripts/check_rooms_table.py

Inserts a throwaway test room, retrieves it by room_number, checks the
defaults (status, is_active, timestamps), verifies that a duplicate
room_number is rejected, then deletes it. This covers the story 87
acceptance criterion "the physical rooms table exists in the database
with all the relevant fields".

Requires SUPABASE_URL and SUPABASE_KEY in the environment or a local .env
file. Because Row Level Security is enabled with no public policies, the
key must be the backend service-role key; the anon key will be denied.
Never commit real keys to Git.
"""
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

    room_number = f"TEST-{uuid.uuid4().hex[:8]}"
    record = {
        "room_number": room_number,
        "name": "חדר בדיקה",
        "building": "בניין בדיקה",
        "floor": 1,
        "capacity": 4,
    }

    room_id = None
    try:
        inserted = supabase.table("rooms").insert(record).execute()
        assert inserted.data, "insert returned no rows"
        room_id = inserted.data[0]["id"]

        fetched = (
            supabase.table("rooms")
            .select("id, room_number, capacity, status, is_active, created_at")
            .eq("room_number", room_number)
            .single()
            .execute()
        )
        room = fetched.data
        assert room["room_number"] == room_number, "retrieved room does not match"
        assert room["capacity"] == 4, "capacity does not match"
        assert room["status"] == "available", "default status is not available"
        assert room["is_active"] is True, "default is_active is not true"
        assert room["created_at"], "created_at was not set"
        print(f"Inserted and retrieved test room {room_number} (id={room_id})")

        # A second room with the same room_number must be rejected.
        try:
            supabase.table("rooms").insert(record).execute()
        except Exception:
            print("Duplicate room_number correctly rejected")
        else:
            print("Rooms table check failed: duplicate room_number was accepted")
            return 1
    except Exception as exc:
        print(f"Rooms table check failed: {exc}")
        print(
            "Check that the migration was applied and that SUPABASE_KEY is "
            "the backend service-role key (RLS denies the anon key)."
        )
        return 1
    finally:
        if room_id is not None:
            supabase.table("rooms").delete().eq("id", room_id).execute()
            print("Test room deleted")

    print("Rooms table check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
