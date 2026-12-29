"""Run a test SELECT query against Supabase (AB#120).

Usage:
    python scripts/check_supabase_query.py [table]

Reads SUPABASE_URL and SUPABASE_KEY from the environment or a local .env
file (copy .env.example to .env and fill in the real values; never commit
them). The table defaults to SUPABASE_CHECK_TABLE or "visits".

Exits non-zero when the connection is not configured or the query fails,
so it can be used as a manual check or in CI with real secrets injected.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "backend"))

from db import SupabaseConfigError, check_database_connection  # noqa: E402


def main() -> int:
    table = sys.argv[1] if len(sys.argv) > 1 else None
    try:
        result = check_database_connection(table=table)
    except SupabaseConfigError as exc:
        print(f"Supabase is not configured: {exc}")
        return 1
    except Exception as exc:
        print(f"Supabase query failed: {exc}")
        print(
            "Check that SUPABASE_URL/SUPABASE_KEY are correct and that the "
            "table exists (set SUPABASE_CHECK_TABLE or pass a table name)."
        )
        return 1
    print(result)
    assert result.get("status") == "ok", "database check did not return ok"
    print("Supabase query check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
