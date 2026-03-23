from __future__ import annotations

from fastapi import HTTPException, Request


def require_athlete_id(request: Request) -> int:
    athlete_id = request.session.get("athlete_id")
    if not athlete_id:
        raise HTTPException(status_code=401, detail="Not connected to Strava")
    return int(athlete_id)

