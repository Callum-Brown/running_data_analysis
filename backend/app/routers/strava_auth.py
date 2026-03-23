from __future__ import annotations

import datetime as dt
import secrets
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse

from app.core.config import settings
from app.db.session import SessionLocal
from app.models import StravaAccount
from app.services.strava_client import StravaClient

router = APIRouter()


@router.get("/auth/strava/login")
async def login_strava(request: Request) -> RedirectResponse:
    state = secrets.token_urlsafe(24)
    request.session["oauth_state"] = state

    params = {
        "client_id": settings.STRAVA_CLIENT_ID,
        "redirect_uri": settings.STRAVA_REDIRECT_URI,
        "response_type": "code",
        "scope": settings.STRAVA_OAUTH_SCOPE,
        "state": state,
    }

    from urllib.parse import urlencode

    qs = urlencode({k: str(v) for k, v in params.items()})
    url = f"{settings.STRAVA_AUTHORIZE_URL}?{qs}"
    return RedirectResponse(url)


@router.get("/auth/strava/callback")
async def callback_strava(request: Request, code: str | None = None, state: str | None = None) -> RedirectResponse:
    if not code or not state:
        raise HTTPException(status_code=400, detail="Missing code/state")

    expected_state = request.session.get("oauth_state")
    if not expected_state or state != expected_state:
        raise HTTPException(status_code=400, detail="Invalid oauth state")

    client = StravaClient()
    try:
        token = await client.exchange_code(code)
        access_token = token["access_token"]
        refresh_token = token.get("refresh_token")
        expires_at_raw = token.get("expires_at")  # unix timestamp seconds
        token_type = token.get("token_type")

        athlete = await client.get_athlete(access_token)
        athlete_id = int(athlete["id"])

        token_expires_at = None
        if expires_at_raw:
            token_expires_at = dt.datetime.fromtimestamp(int(expires_at_raw), tz=dt.timezone.utc)

        with SessionLocal() as db:
            existing: StravaAccount | None = db.query(StravaAccount).filter(StravaAccount.athlete_id == athlete_id).one_or_none()
            if existing is None:
                db.add(
                    StravaAccount(
                        athlete_id=athlete_id,
                        access_token=access_token,
                        refresh_token=refresh_token,
                        token_expires_at=token_expires_at,
                        token_type=token_type,
                    )
                )
            else:
                existing.access_token = access_token
                existing.refresh_token = refresh_token
                existing.token_expires_at = token_expires_at
                existing.token_type = token_type
            db.commit()

        request.session["athlete_id"] = athlete_id
        return RedirectResponse(url=f"{settings.FRONTEND_BASE_URL}/")
    finally:
        await client.close()


@router.post("/auth/logout")
def logout_strava(request: Request) -> dict:
    request.session.clear()
    return {"ok": True}

