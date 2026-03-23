from __future__ import annotations

import datetime as dt
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.config import settings


def parse_strava_iso_datetime(value: str) -> dt.datetime:
    # Strava returns ISO 8601 strings like "2026-03-23T12:34:56Z".
    # `fromisoformat` needs an explicit UTC offset.
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    return dt.datetime.fromisoformat(value)


class StravaClient:
    def __init__(self) -> None:
        self._http = httpx.AsyncClient(timeout=30)

    async def close(self) -> None:
        await self._http.aclose()

    async def exchange_code(self, code: str) -> Dict[str, Any]:
        data = {
            "client_id": settings.STRAVA_CLIENT_ID,
            "client_secret": settings.STRAVA_CLIENT_SECRET,
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": settings.STRAVA_REDIRECT_URI,
        }
        res = await self._http.post(settings.STRAVA_TOKEN_URL, data=data)
        res.raise_for_status()
        return res.json()

    async def refresh_access_token(self, refresh_token: str) -> Dict[str, Any]:
        data = {
            "client_id": settings.STRAVA_CLIENT_ID,
            "client_secret": settings.STRAVA_CLIENT_SECRET,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
        }
        res = await self._http.post(settings.STRAVA_TOKEN_URL, data=data)
        res.raise_for_status()
        return res.json()

    async def get_athlete(self, access_token: str) -> Dict[str, Any]:
        res = await self._http.get(settings.STRAVA_ATHLETE_URL, headers=self._auth_headers(access_token))
        res.raise_for_status()
        return res.json()

    async def fetch_activities(
        self,
        access_token: str,
        *,
        after_timestamp: Optional[int],
        per_page: int = 200,
        max_pages: int = 20,
    ) -> Tuple[List[Dict[str, Any]], int]:
        page = 1
        out: List[Dict[str, Any]] = []
        total_fetched = 0

        while page <= max_pages:
            params: Dict[str, Any] = {"per_page": per_page, "page": page}
            if after_timestamp is not None:
                params["after"] = after_timestamp

            res = await self._http.get(
                settings.STRAVA_ACTIVITIES_URL,
                headers=self._auth_headers(access_token),
                params=params,
            )
            res.raise_for_status()
            batch = res.json()
            if not batch:
                break

            out.extend(batch)
            total_fetched += len(batch)

            # If we got fewer than `per_page`, Strava usually won't have more pages.
            if len(batch) < per_page:
                break

            page += 1

        return out, total_fetched

    @staticmethod
    def _auth_headers(access_token: str) -> Dict[str, str]:
        return {"Authorization": f"Bearer {access_token}"}

