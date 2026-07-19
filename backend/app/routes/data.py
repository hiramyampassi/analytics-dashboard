from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from app.services.analysis_service import compute_summary, get_trends
from app.services.data_generator import generate_sales_data

router = APIRouter(tags=["data"])


def _apply_filters(
    records: List[dict],
    region: Optional[str],
    category: Optional[str],
) -> List[dict]:
    filtered = records

    if region:
        region_value = region.strip().lower()
        filtered = [row for row in filtered if str(row.get("region", "")).lower() == region_value]

    if category:
        category_value = category.strip().lower()
        filtered = [
            row for row in filtered if str(row.get("category", "")).lower() == category_value
        ]

    return filtered


@router.get("/data")
def get_data(
    region: Optional[str] = Query(default=None, description="Filter by region"),
    category: Optional[str] = Query(default=None, description="Filter by category"),
    days: int = Query(default=30, ge=1, le=365, description="Number of days to generate"),
) -> dict:
    records = generate_sales_data(days=days)
    filtered = _apply_filters(records, region=region, category=category)

    return {
        "days": days,
        "filters": {
            "region": region,
            "category": category,
        },
        "count": len(filtered),
        "data": filtered,
    }


@router.get("/summary")
def get_summary(
    region: Optional[str] = Query(default=None, description="Filter by region"),
    category: Optional[str] = Query(default=None, description="Filter by category"),
    days: int = Query(default=30, ge=1, le=365, description="Number of days to generate"),
) -> dict:
    records = generate_sales_data(days=days)
    filtered = _apply_filters(records, region=region, category=category)

    if not filtered:
        raise HTTPException(status_code=404, detail="No data found for provided filters")

    summary = compute_summary(filtered)

    return {
        "days": days,
        "filters": {
            "region": region,
            "category": category,
        },
        "count": len(filtered),
        "summary": summary,
    }


@router.get("/trends")
def get_data_trends(
    metric: str = Query(default="sales", description="Trend metric: sales, units, profit"),
    region: Optional[str] = Query(default=None, description="Filter by region"),
    category: Optional[str] = Query(default=None, description="Filter by category"),
    days: int = Query(default=30, ge=1, le=365, description="Number of days to generate"),
) -> dict:
    records = generate_sales_data(days=days)
    filtered = _apply_filters(records, region=region, category=category)

    if not filtered:
        raise HTTPException(status_code=404, detail="No data found for provided filters")

    try:
        trend_data = get_trends(filtered, metric=metric)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "metric": metric,
        "days": days,
        "filters": {
            "region": region,
            "category": category,
        },
        "count": len(trend_data),
        "trends": trend_data,
    }
