"""Verify the users table end to end (AB#122).

Usage:
    python scripts/check_users_table.py

Inserts a throwaway test user, retrieves it by email, checks the defaults
(role, is_active, timestamps), then deletes it. This covers the story 86
acceptance criterion "a new user can be added and retrieved".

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

    email = f"check-{uuid.uuid4().hex[:12]}@example.com"
    record = {
        "full_name": "בדיקת מערכת",
        "email": email,
        # Not a real credential: a placeholder hash for a deleted test row.
        "password_hash": "test-only-not-a-real-hash",
    }

    user_id = None
    try:
        inserted = supabase.table("users").insert(record).execute()
        assert inserted.data, "insert returned no rows"
        user_id = inserted.data[0]["id"]

        fetched = (
            supabase.table("users")
            .select("id, full_name, email, role, is_active, created_at")
            .eq("email", email)
            .single()
            .execute()
        )
        user = fetched.data
        assert user["email"] == email, "retrieved user email does not match"
        assert user["role"] == "client", "default role is not client"
        assert user["is_active"] is True, "default is_active is not true"
        assert user["created_at"], "created_at was not set"
        print(f"Inserted and retrieved test user {email} (id={user_id})")
    except Exception as exc:
        print(f"Users table check failed: {exc}")
        print(
            "Check that the migration was applied and that SUPABASE_KEY is "
            "the backend service-role key (RLS denies the anon key)."
        )
        return 1
    finally:
        if user_id is not None:
            supabase.table("users").delete().eq("id", user_id).execute()
            print("Test user deleted")

    print("Users table check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
