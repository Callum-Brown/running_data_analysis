from __future__ import annotations

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import settings
from app.db.session import engine
from app.models.base import Base
from app.models import Activity, StravaAccount  # noqa: F401

from app.routers.analysis import router as analysis_router
from app.routers.activities import router as activities_router
from app.routers.me import router as me_router
from app.routers.strava_auth import router as strava_auth_router


def create_app() -> FastAPI:
    app = FastAPI(title="Strava Analysis API")

    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.SESSION_SECRET,
        session_cookie=settings.SESSION_COOKIE_NAME,
        same_site="lax",
        https_only=False,  # local dev
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(me_router, prefix="/api")
    app.include_router(strava_auth_router, prefix="/api")
    app.include_router(activities_router, prefix="/api")
    app.include_router(analysis_router, prefix="/api")

    @app.on_event("startup")
    def _create_tables() -> None:
        # For MVP/local development only; later swap to Alembic migrations.
        if settings.SKIP_DB_INIT:
            return
        Base.metadata.create_all(bind=engine)

    @app.get("/api/health")
    def health() -> dict:
        return {"ok": True}

    return app


app = create_app()


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

