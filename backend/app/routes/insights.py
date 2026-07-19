from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
from time import monotonic, perf_counter
from typing import Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.analysis_service import compute_summary, get_trends
from app.services.data_generator import generate_sales_data
from app.services.groq_service import generate_insights

router = APIRouter(tags=["insights"])


CACHE_TTL_SECONDS = 600.0
_GENERATION_TIME_DEFAULT = 2.5
_MAX_HISTORY = 50


@dataclass
class CacheEntry:
    insights: str
    summary: Dict
    trend_points: int
    created_at: str
    expires_at: float


class InsightsFilters(BaseModel):
    region: Optional[str] = Field(default=None, description="Filter by region")
    category: Optional[str] = Field(default=None, description="Filter by category")
    days: int = Field(default=30, ge=1, le=365, description="Number of days to analyze")
    metric: str = Field(default="sales", description="Trend metric: sales, units, profit")


_INSIGHTS_CACHE: Dict[str, CacheEntry] = {}
_CACHE_LOCK = Lock()
_GENERATION_HISTORY: List[float] = []


def _cache_key(filters: InsightsFilters) -> str:
    return "|".join(
        [
            str(filters.region or "").strip().lower(),
            str(filters.category or "").strip().lower(),
            str(filters.days),
            str(filters.metric).strip().lower(),
        ]
    )


def _apply_filters(records: List[dict], region: Optional[str], category: Optional[str]) -> List[dict]:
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


def _estimate_generation_seconds(cache_hit: bool) -> float:
    if cache_hit:
        return 0.02

    if not _GENERATION_HISTORY:
        return _GENERATION_TIME_DEFAULT

    avg_time = sum(_GENERATION_HISTORY) / len(_GENERATION_HISTORY)
    return max(0.25, min(12.0, avg_time))


def _record_generation_time(seconds: float) -> None:
    _GENERATION_HISTORY.append(seconds)
    if len(_GENERATION_HISTORY) > _MAX_HISTORY:
        del _GENERATION_HISTORY[0 : len(_GENERATION_HISTORY) - _MAX_HISTORY]


@router.post("/insights")
def create_insights(filters: InsightsFilters) -> Dict:
    cache_key = _cache_key(filters)

    with _CACHE_LOCK:
        entry = _INSIGHTS_CACHE.get(cache_key)
        now = monotonic()
        if entry and entry.expires_at > now:
            return {
                "filters": filters.model_dump(),
                "cache_hit": True,
                "estimated_generation_seconds": round(_estimate_generation_seconds(True), 2),
                "actual_generation_seconds": 0.0,
                "generated_at": entry.created_at,
                "summary": entry.summary,
                "trend_points": entry.trend_points,
                "insights": entry.insights,
            }

        if entry and entry.expires_at <= now:
            _INSIGHTS_CACHE.pop(cache_key, None)

    estimated = _estimate_generation_seconds(False)
    start = perf_counter()

    records = generate_sales_data(days=filters.days)
    filtered = _apply_filters(records, region=filters.region, category=filters.category)

    if not filtered:
        raise HTTPException(status_code=404, detail="No data found for provided filters")

    try:
        trends = get_trends(filtered, metric=filters.metric)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    summary = compute_summary(filtered)
    insights_text = generate_insights(summary=summary, trends=trends)

    actual = perf_counter() - start
    _record_generation_time(actual)

    created_at = datetime.now(timezone.utc).isoformat()
    cache_entry = CacheEntry(
        insights=insights_text,
        summary=summary,
        trend_points=len(trends),
        created_at=created_at,
        expires_at=monotonic() + CACHE_TTL_SECONDS,
    )

    with _CACHE_LOCK:
        _INSIGHTS_CACHE[cache_key] = cache_entry

    return {
        "filters": filters.model_dump(),
        "cache_hit": False,
        "estimated_generation_seconds": round(estimated, 2),
        "actual_generation_seconds": round(actual, 2),
        "generated_at": created_at,
        "summary": summary,
        "trend_points": len(trends),
        "insights": insights_text,
    }
