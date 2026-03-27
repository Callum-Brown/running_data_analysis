from __future__ import annotations

import datetime as dt
from typing import List

from fastapi import APIRouter, Query, Request
from sqlalchemy import and_, case, desc, func, select

from app.db.session import SessionLocal
from app.models import Activity
from app.routers.deps import require_athlete_id

router = APIRouter()


def month_label(d: dt.datetime) -> str:
    return f"{d.year:04d}-{d.month:02d}"


def iter_months(end: dt.datetime, count: int) -> List[dt.datetime]:
    # Returns month start datetimes, oldest -> newest.
    out: List[dt.datetime] = []
    # Normalize to month start
    cursor = end.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    for _ in range(count):
        out.append(cursor)
        # Step back one month
        if cursor.month == 1:
            cursor = cursor.replace(year=cursor.year - 1, month=12)
        else:
            cursor = cursor.replace(month=cursor.month - 1)
    return list(reversed(out))


@router.get("/analysis/monthly-distance")
def monthly_distance(request: Request, months: int = Query(12, ge=1, le=120)) -> dict:
    athlete_id = require_athlete_id(request)

    end = dt.datetime.now(tz=dt.timezone.utc)
    min_date = end - dt.timedelta(days=months * 31)

    with SessionLocal() as db:
        month_expr = func.date_trunc("month", Activity.start_date)
        stmt = (
            select(month_expr.label("month"), (func.sum(Activity.distance_m) / 1000.0).label("distance_km"))
            .where(Activity.athlete_id == athlete_id)
            .where(Activity.start_date >= min_date)
            .group_by(month_expr)
            .order_by(month_expr)
        )
        rows = db.execute(stmt).all()

    dist_by_month = {month_label(r.month): float(r.distance_km or 0.0) for r in rows}

    points = []
    for m in iter_months(end, months):
        label = month_label(m)
        points.append({"month": label, "distance_km": round(dist_by_month.get(label, 0.0), 3)})

    return {"points": points}


@router.get("/analysis/summary")
def summary(request: Request, months: int = Query(12, ge=1, le=120)) -> dict:
    athlete_id = require_athlete_id(request)

    end = dt.datetime.now(tz=dt.timezone.utc)
    min_date = end - dt.timedelta(days=months * 31)

    with SessionLocal() as db:
        total_distance_km = db.execute(
            select((func.sum(Activity.distance_m) / 1000.0).label("v")).where(Activity.athlete_id == athlete_id).where(Activity.start_date >= min_date)
        ).scalar_one()

        total_elapsed_hours = db.execute(
            select((func.sum(Activity.elapsed_time_s) / 3600.0).label("v")).where(Activity.athlete_id == athlete_id).where(Activity.start_date >= min_date)
        ).scalar_one()

        total_elevation_gain_m = db.execute(
            select(func.sum(Activity.total_elevation_gain_m).label("v")).where(Activity.athlete_id == athlete_id).where(Activity.start_date >= min_date)
        ).scalar_one()

        total_activities = db.execute(
            select(func.count(Activity.strava_activity_id)).where(Activity.athlete_id == athlete_id).where(Activity.start_date >= min_date)
        ).scalar_one()

        best_distance_m = db.execute(
            select(func.max(Activity.distance_m)).where(Activity.athlete_id == athlete_id).where(Activity.start_date >= min_date)
        ).scalar_one()

        best_elevation_gain_m = db.execute(
            select(func.max(Activity.total_elevation_gain_m)).where(Activity.athlete_id == athlete_id).where(Activity.start_date >= min_date)
        ).scalar_one()

        type_rows = db.execute(
            select(Activity.type.label("type"), func.count().label("count"), (func.sum(Activity.distance_m) / 1000.0).label("distance_km")).where(Activity.athlete_id == athlete_id)
            .where(Activity.start_date >= min_date)
            .group_by(Activity.type)
        ).all()

    types = {}
    for r in type_rows:
        t = r.type or "Unknown"
        types[t] = {"count": int(r.count), "distance_km": float(r.distance_km or 0.0)}

    return {
        "months": months,
        "total_distance_km": round(float(total_distance_km or 0.0), 3),
        "total_elapsed_hours": round(float(total_elapsed_hours or 0.0), 3),
        "total_elevation_gain_m": round(float(total_elevation_gain_m or 0.0), 1),
        "total_activities": int(total_activities or 0),
        "best_distance_km": round(float((best_distance_m or 0.0) / 1000.0), 3),
        "best_elevation_gain_m": round(float(best_elevation_gain_m or 0.0), 1),
        "types": types,
    }


@router.get("/analysis/weekly-distance")
def weekly_distance(request: Request, weeks: int = Query(26, ge=1, le=520)) -> dict:
    athlete_id = require_athlete_id(request)

    end = dt.datetime.now(tz=dt.timezone.utc)
    min_date = end - dt.timedelta(days=weeks * 7)

    with SessionLocal() as db:
        week_expr = func.date_trunc("week", Activity.start_date)
        stmt = (
            select(week_expr.label("week"), (func.sum(Activity.distance_m) / 1000.0).label("distance_km"))
            .where(Activity.athlete_id == athlete_id)
            .where(Activity.start_date >= min_date)
            .group_by(week_expr)
            .order_by(week_expr)
        )
        rows = db.execute(stmt).all()

    points = []
    for r in rows:
        week_start = r.week
        week_label = week_start.date().isoformat() if week_start else ""
        points.append({"week": week_label, "distance_km": round(float(r.distance_km or 0.0), 3)})

    return {"points": points}


@router.get("/analysis/monthly-elevation-gain")
def monthly_elevation_gain(request: Request, months: int = Query(12, ge=1, le=120)) -> dict:
    athlete_id = require_athlete_id(request)

    end = dt.datetime.now(tz=dt.timezone.utc)
    min_date = end - dt.timedelta(days=months * 31)

    with SessionLocal() as db:
        month_expr = func.date_trunc("month", Activity.start_date)
        stmt = (
            select(month_expr.label("month"), func.sum(Activity.total_elevation_gain_m).label("elevation_gain_m"))
            .where(Activity.athlete_id == athlete_id)
            .where(Activity.start_date >= min_date)
            .group_by(month_expr)
            .order_by(month_expr)
        )
        rows = db.execute(stmt).all()

    dist_by_month = {month_label(r.month): float(r.elevation_gain_m or 0.0) for r in rows}
    points = []
    for m in iter_months(end, months):
        label = month_label(m)
        points.append({"month": label, "elevation_gain_m": round(dist_by_month.get(label, 0.0), 1)})

    return {"points": points}


@router.get("/analysis/monthly-distance-by-type")
def monthly_distance_by_type(request: Request, months: int = Query(12, ge=1, le=120), top_types: int = Query(4, ge=1, le=10)) -> dict:
    athlete_id = require_athlete_id(request)

    end = dt.datetime.now(tz=dt.timezone.utc)
    min_date = end - dt.timedelta(days=months * 31)

    # First, pick top types by distance within the range.
    with SessionLocal() as db:
        type_totals = db.execute(
            select((Activity.type.label("type")), (func.sum(Activity.distance_m) / 1000.0).label("distance_km"))
            .where(Activity.athlete_id == athlete_id)
            .where(Activity.start_date >= min_date)
            .group_by(Activity.type)
            .order_by(desc(func.sum(Activity.distance_m)))
            .limit(top_types)
        ).all()

        chosen_types = [r.type or "Unknown" for r in type_totals]

        if not chosen_types:
            return {"types": [], "points": []}

        month_expr = func.date_trunc("month", Activity.start_date)
        # Summarize distances per (month, type)
        rows = db.execute(
            select(month_expr.label("month"), Activity.type.label("type"), (func.sum(Activity.distance_m) / 1000.0).label("distance_km"))
            .where(Activity.athlete_id == athlete_id)
            .where(Activity.start_date >= min_date)
            .where(Activity.type.in_(chosen_types))
            .group_by(month_expr, Activity.type)
            .order_by(month_expr)
        ).all()

    # Build mapping: month -> type -> distance_km
    dist_map: dict[str, dict[str, float]] = {}
    for r in rows:
        m = month_label(r.month)
        t = r.type or "Unknown"
        dist_map.setdefault(m, {})[t] = float(r.distance_km or 0.0)

    points = []
    for m in iter_months(end, months):
        label = month_label(m)
        by_type = {t: round(dist_map.get(label, {}).get(t, 0.0), 3) for t in chosen_types}
        points.append({"month": label, "distances": by_type})

    return {"types": chosen_types, "points": points}


@router.get("/analysis/top-activities")
def top_activities(request: Request, months: int = Query(12, ge=1, le=120), limit: int = Query(5, ge=1, le=50)) -> dict:
    athlete_id = require_athlete_id(request)

    end = dt.datetime.now(tz=dt.timezone.utc)
    min_date = end - dt.timedelta(days=months * 31)

    # Compute pace using elapsed_time_s and distance_m (if available).
    # pace_s_per_km = elapsed_s / (distance_km)
    # = elapsed_s / (distance_m/1000) = elapsed_s*1000/distance_m
    pace_expr = case(
        (and_(Activity.distance_m.isnot(None), Activity.elapsed_time_s.isnot(None), Activity.distance_m > 0), (Activity.elapsed_time_s * 1000.0 / Activity.distance_m)),
        else_=None,
    )

    with SessionLocal() as db:
        stmt = (
            select(
                Activity.strava_activity_id.label("id"),
                Activity.name,
                Activity.type,
                Activity.start_date,
                (Activity.distance_m / 1000.0).label("distance_km"),
                Activity.total_elevation_gain_m.label("elevation_gain_m"),
                pace_expr.label("pace_s_per_km"),
            )
            .where(Activity.athlete_id == athlete_id)
            .where(Activity.start_date >= min_date)
            .order_by(Activity.distance_m.desc().nullslast())
            .limit(limit)
        )
        rows = db.execute(stmt).all()

    activities = []
    for r in rows:
        pace = r.pace_s_per_km
        activities.append(
            {
                "id": int(r.id),
                "name": r.name,
                "type": r.type,
                "date": r.start_date.date().isoformat() if r.start_date else None,
                "distance_km": round(float(r.distance_km or 0.0), 3),
                "elevation_gain_m": round(float(r.elevation_gain_m or 0.0), 1),
                "pace_s_per_km": None if pace is None else round(float(pace), 1),
            }
        )

    return {"activities": activities}


@router.get("/analysis/distance-elevation-scatter")
def distance_elevation_scatter(request: Request, months: int = Query(12, ge=1, le=120), min_distance_km: float = Query(1.0, ge=0, le=5000)) -> dict:
    athlete_id = require_athlete_id(request)

    end = dt.datetime.now(tz=dt.timezone.utc)
    min_date = end - dt.timedelta(days=months * 31)

    with SessionLocal() as db:
        stmt = (
            select(
                (Activity.distance_m / 1000.0).label("distance_km"),
                Activity.total_elevation_gain_m.label("elevation_gain_m"),
                Activity.type.label("type"),
            )
            .where(Activity.athlete_id == athlete_id)
            .where(Activity.start_date >= min_date)
            .where(Activity.distance_m.isnot(None))
            .where(Activity.total_elevation_gain_m.isnot(None))
            .where((Activity.distance_m / 1000.0) >= min_distance_km)
            .order_by(Activity.start_date.desc())
            .limit(500)
        )
        rows = db.execute(stmt).all()

    points = []
    for r in rows:
        if r.distance_km is None or r.elevation_gain_m is None:
            continue
        points.append(
            {
                "x_distance_km": round(float(r.distance_km), 3),
                "y_elevation_gain_m": round(float(r.elevation_gain_m), 1),
                "type": r.type or "Unknown",
            }
        )

    return {"points": points}

