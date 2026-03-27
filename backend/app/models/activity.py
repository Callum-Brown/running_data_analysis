from __future__ import annotations

import datetime as dt

from sqlalchemy import BigInteger, DateTime, Float, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Activity(Base):
    __tablename__ = "activities"

    # Strava activity IDs are globally unique; we use it as PK for simpler upserts.
    # Use BIGINT: Strava IDs exceed 32-bit integer range.
    strava_activity_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)

    athlete_id: Mapped[int] = mapped_column(Integer, nullable=False)

    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    type: Mapped[str | None] = mapped_column(String(50), nullable=True)

    start_date: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    distance_m: Mapped[float | None] = mapped_column(Float, nullable=True)
    elapsed_time_s: Mapped[int | None] = mapped_column(Integer, nullable=True)
    moving_time_s: Mapped[int | None] = mapped_column(Integer, nullable=True)
    total_elevation_gain_m: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Common extra fields we can use for richer charts.
    average_speed_mps: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_speed_mps: Mapped[float | None] = mapped_column(Float, nullable=True)
    average_heartrate_bpm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    max_heartrate_bpm: Mapped[int | None] = mapped_column(Integer, nullable=True)
    calories: Mapped[int | None] = mapped_column(Integer, nullable=True)
    average_cadence_rpm: Mapped[float | None] = mapped_column(Float, nullable=True)

    raw: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)

    __table_args__ = (UniqueConstraint("strava_activity_id", name="uq_activity_id"),)

