from __future__ import annotations

import datetime as dt
from typing import Any, Dict, List

from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.db.session import SessionLocal
from app.models import Activity, StravaAccount
from app.routers.deps import require_athlete_id
from app.services.strava_client import StravaClient, parse_strava_iso_datetime

router = APIRouter()


def token_is_expired(token_expires_at: dt.datetime | None) -> bool:
    if not token_expires_at:
        return True
    # Refresh a bit before actual expiry.
    return token_expires_at <= dt.datetime.now(tz=dt.timezone.utc) + dt.timedelta(seconds=60)


@router.get("/activities/sync")
async def sync_activities(
    request: Request,
    months: int = Query(24, ge=1, le=120),
) -> dict:
    athlete_id = require_athlete_id(request)

    with SessionLocal() as db:
        account: StravaAccount | None = db.query(StravaAccount).filter(StravaAccount.athlete_id == athlete_id).one_or_none()
        if account is None:
            raise HTTPException(status_code=401, detail="Strava account not found")

        access_token = account.access_token
        refresh_token = account.refresh_token

        if token_is_expired(account.token_expires_at):
            if not refresh_token:
                raise HTTPException(status_code=401, detail="Strava refresh token missing; reconnect required")

    client = StravaClient()
    try:
        # Refresh token if needed (read/modify DB under one connection).
        with SessionLocal() as db:
            account = db.query(StravaAccount).filter(StravaAccount.athlete_id == athlete_id).one_or_none()
            assert account is not None

            if token_is_expired(account.token_expires_at):
                token = await client.refresh_access_token(account.refresh_token)  # type: ignore[arg-type]
                account.access_token = token["access_token"]
                account.refresh_token = token.get("refresh_token") or account.refresh_token

                expires_at_raw = token.get("expires_at")
                token_expires_at = None
                if expires_at_raw:
                    token_expires_at = dt.datetime.fromtimestamp(int(expires_at_raw), tz=dt.timezone.utc)
                account.token_expires_at = token_expires_at
                account.token_type = token.get("token_type")
                db.commit()

            access_token = account.access_token

        after_ts = int((dt.datetime.now(tz=dt.timezone.utc) - dt.timedelta(days=months * 31)).timestamp())
        activities, fetched = await client.fetch_activities(access_token, after_timestamp=after_ts, per_page=200, max_pages=30)

        if not activities:
            return {"ok": True, "activities_fetched": fetched, "activities_upserted": 0}

        # Prepare upsert rows
        rows: List[Dict[str, Any]] = []
        for a in activities:
            start_date_raw = a.get("start_date")
            if not start_date_raw:
                continue

            rows.append(
                {
                    "strava_activity_id": int(a["id"]),
                    "athlete_id": athlete_id,
                    "name": a.get("name"),
                    "type": a.get("type"),
                    "start_date": parse_strava_iso_datetime(start_date_raw),
                    "distance_m": a.get("distance"),
                    "elapsed_time_s": a.get("elapsed_time"),
                    "moving_time_s": a.get("moving_time"),
                    "total_elevation_gain_m": a.get("total_elevation_gain"),
                    "average_speed_mps": a.get("average_speed"),
                    "max_speed_mps": a.get("max_speed"),
                    "average_heartrate_bpm": a.get("average_heartrate"),
                    "max_heartrate_bpm": a.get("max_heartrate"),
                    "calories": a.get("calories"),
                    "average_cadence_rpm": a.get("average_cadence"),
                    "raw": a,
                }
            )

        with SessionLocal() as db:
            stmt = insert(Activity).values(rows)
            # Update fields on conflict by PK.
            update_cols = {
                "athlete_id": stmt.excluded.athlete_id,
                "name": stmt.excluded.name,
                "type": stmt.excluded.type,
                "start_date": stmt.excluded.start_date,
                "distance_m": stmt.excluded.distance_m,
                "elapsed_time_s": stmt.excluded.elapsed_time_s,
                "moving_time_s": stmt.excluded.moving_time_s,
                "total_elevation_gain_m": stmt.excluded.total_elevation_gain_m,
                "average_speed_mps": stmt.excluded.average_speed_mps,
                "max_speed_mps": stmt.excluded.max_speed_mps,
                "average_heartrate_bpm": stmt.excluded.average_heartrate_bpm,
                "max_heartrate_bpm": stmt.excluded.max_heartrate_bpm,
                "calories": stmt.excluded.calories,
                "average_cadence_rpm": stmt.excluded.average_cadence_rpm,
                "raw": stmt.excluded.raw,
            }
            stmt = stmt.on_conflict_do_update(index_elements=[Activity.strava_activity_id], set_=update_cols)
            result = db.execute(stmt)
            db.commit()

            upserted = len(rows)

        return {"ok": True, "activities_fetched": fetched, "activities_upserted": upserted}
    finally:
        await client.close()

