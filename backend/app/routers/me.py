from __future__ import annotations

from fastapi import APIRouter, Request

from app.routers.deps import require_athlete_id

router = APIRouter()


@router.get("/me")
def me(request: Request) -> dict:
    athlete_id = require_athlete_id(request)
    return {"athlete_id": athlete_id}

