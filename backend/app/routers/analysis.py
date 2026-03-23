from __future__ import annotations

import datetime as dt
from typing import List

from fastapi import APIRouter, Query, Request
from sqlalchemy import func, select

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

