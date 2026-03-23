from __future__ import annotations

from typing import ClassVar, List

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    backend_dir: ClassVar[Path] = Path(__file__).resolve().parents[2]
    model_config = SettingsConfigDict(env_file=str(backend_dir / ".env"), extra="ignore")

    # Database
    DATABASE_URL: str = "postgresql+psycopg://strava:strava@localhost:5432/strava_analysis"

    # Session (cookie) auth
    SESSION_SECRET: str = "change-me-in-.env"
    SESSION_COOKIE_NAME: str = "session"
    SKIP_DB_INIT: bool = False

    # Strava OAuth
    STRAVA_CLIENT_ID: str
    STRAVA_CLIENT_SECRET: str
    STRAVA_REDIRECT_URI: str
    STRAVA_OAUTH_SCOPE: str = "activity:read_all"

    STRAVA_AUTHORIZE_URL: str = "https://www.strava.com/oauth/authorize"
    STRAVA_TOKEN_URL: str = "https://www.strava.com/oauth/token"
    STRAVA_ATHLETE_URL: str = "https://www.strava.com/api/v3/athlete"
    STRAVA_ACTIVITIES_URL: str = "https://www.strava.com/api/v3/athlete/activities"

    # Frontend/transport
    FRONTEND_BASE_URL: str = "http://localhost:5173"
    # Comma-separated for ease of local configuration
    CORS_ALLOW_ORIGINS_RAW: str = "http://localhost:5173"

    def cors_allow_origins(self) -> List[str]:
        return [o.strip() for o in self.CORS_ALLOW_ORIGINS_RAW.split(",") if o.strip()]


settings = Settings()

