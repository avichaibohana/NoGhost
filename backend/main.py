from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from db import get_supabase_client_or_none, is_supabase_configured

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
