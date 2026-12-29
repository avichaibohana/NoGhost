"""Supabase connection for the NoGhost backend (AB#119).

Connection details come from environment variables only:

- ``SUPABASE_URL``: project URL, e.g. https://<project-ref>.supabase.co
- ``SUPABASE_KEY``: API key for the project (Settings -> API in Supabase)

Copy ``.env.example`` to a local ``.env`` file and fill in the real values
there. The ``.env`` file is git-ignored; never commit real keys to Git.
"""

import os
from functools import lru_cache
from urllib.parse import urlparse

from dotenv import load_dotenv
from supabase import Client, create_client

# Load a local .env file when running outside Docker. In Docker Compose the
# variables are injected through env_file, and load_dotenv() is a no-op for
# variables that are already set.
load_dotenv()

_PLACEHOLDER_MARKERS = ("your-project-ref", "your-supabase")


class SupabaseConfigError(RuntimeError):
    """Raised when the Supabase connection is not configured correctly."""


def _is_placeholder(value: str) -> bool:
    return any(marker in value for marker in _PLACEHOLDER_MARKERS)


def get_supabase_settings() -> tuple[str, str]:
    """Return (url, key) from the environment, validating both values.

    Raises SupabaseConfigError with a message that names the problem without
    ever including the key itself.
    """
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_KEY", "").strip()

    if not url or _is_placeholder(url):
        raise SupabaseConfigError(
            "SUPABASE_URL is not set. Copy .env.example to .env and fill in "
            "the project URL from Supabase (Settings -> API)."
        )
    if not key or _is_placeholder(key):
        raise SupabaseConfigError(
            "SUPABASE_KEY is not set. Copy .env.example to .env and fill in "
            "the API key from Supabase (Settings -> API)."
        )

    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise SupabaseConfigError(
            "SUPABASE_URL must be an https URL, "
            "for example https://<project-ref>.supabase.co"
        )

    return url, key


def is_supabase_configured() -> bool:
    """True when SUPABASE_URL and SUPABASE_KEY are set to real values."""
    try:
        get_supabase_settings()
    except SupabaseConfigError:
        return False
    return True


@lru_cache(maxsize=1)
def get_supabase_client() -> Client:
    """Create (once) and return the shared Supabase client.

    Raises SupabaseConfigError if the connection is not configured, so a
    missing .env fails loudly instead of silently talking to nothing.
    """
    url, key = get_supabase_settings()
    return create_client(url, key)


def get_supabase_client_or_none() -> Client | None:
    """Return the client, or None when Supabase is not configured.

    Used by endpoints that are allowed to run in local mode without a
    database (for example during early development).
    """
    if not is_supabase_configured():
        return None
    return get_supabase_client()


# Table used by the connection check query. "visits" is the table the
# existing backend endpoints already query; override with the
# SUPABASE_CHECK_TABLE environment variable (for example "users" once
# AB#122 creates it).
DEFAULT_CHECK_TABLE = "visits"


def check_database_connection(
    client: Client | None = None, table: str | None = None
) -> dict:
    """Run a simple SELECT against Supabase and report the result (AB#120).

    Returns a small status dict without any row data, so it is safe to
    expose from a health endpoint. Raises SupabaseConfigError when the
    connection is not configured, and lets query errors propagate so the
    caller can report them.
    """
    check_table = (
        table or os.getenv("SUPABASE_CHECK_TABLE", "").strip() or DEFAULT_CHECK_TABLE
    )
    supabase = client if client is not None else get_supabase_client()
    response = supabase.table(check_table).select("*").limit(1).execute()
    rows = response.data or []
    return {
        "status": "ok",
        "database": "supabase",
        "table": check_table,
        "rows_returned": len(rows),
    }
