from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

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
