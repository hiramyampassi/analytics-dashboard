from __future__ import annotations

from typing import Dict, List

import pandas as pd


REQUIRED_COLUMNS = {"date", "product", "category", "region", "sales", "units", "profit"}
NUMERIC_COLUMNS = {"sales", "units", "profit"}


def _to_dataframe(data) -> pd.DataFrame:
    """Normalize input records into a validated DataFrame."""
    if data is None:
        raise ValueError("data cannot be None")

    df = pd.DataFrame(data)

    if df.empty:
        missing = sorted(REQUIRED_COLUMNS)
        raise ValueError(f"data is empty; required columns: {missing}")

    missing_columns = REQUIRED_COLUMNS - set(df.columns)
    if missing_columns:
        raise ValueError(f"missing required columns: {sorted(missing_columns)}")

    df = df.copy()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    df = df.dropna(subset=["date", "sales", "units", "profit", "category"])

    if df.empty:
        raise ValueError("no valid rows after data normalization")

    return df


def aggregate_by_category(data, category) -> Dict:
    """Aggregate core metrics for a specific category."""
    df = _to_dataframe(data)
    category_name = str(category).strip()

    if not category_name:
        raise ValueError("category cannot be empty")

    filtered = df[df["category"] == category_name]

    if filtered.empty:
        return {
            "category": category_name,
            "records": 0,
            "total_sales": 0.0,
            "total_units": 0,
            "total_profit": 0.0,
            "avg_ticket": 0.0,
            "profit_margin": 0.0,
        }

    total_sales = float(filtered["sales"].sum())
    total_units = int(filtered["units"].sum())
    total_profit = float(filtered["profit"].sum())

    avg_ticket = total_sales / total_units if total_units > 0 else 0.0
    profit_margin = (total_profit / total_sales) if total_sales > 0 else 0.0

    return {
        "category": category_name,
        "records": int(filtered.shape[0]),
        "total_sales": round(total_sales, 2),
        "total_units": total_units,
        "total_profit": round(total_profit, 2),
        "avg_ticket": round(avg_ticket, 2),
        "profit_margin": round(profit_margin, 4),
    }


def get_trends(data, metric) -> List[Dict]:
    """Return daily trend series for the requested metric."""
    df = _to_dataframe(data)
    metric_name = str(metric).strip().lower()

    if metric_name not in NUMERIC_COLUMNS:
        allowed = sorted(NUMERIC_COLUMNS)
        raise ValueError(f"metric must be one of {allowed}")

    daily = (
        df.assign(day=df["date"].dt.date)
        .groupby("day", as_index=False)[metric_name]
        .sum()
        .sort_values("day")
    )

    return [
        {
            "date": row.day.isoformat(),
            metric_name: round(float(getattr(row, metric_name)), 2),
        }
        for row in daily.itertuples(index=False)
    ]


def compute_summary(data) -> Dict:
    """Compute summary stats for sales: total, average, max and min."""
    df = _to_dataframe(data)
    sales_series = df["sales"]

    total_sales = float(sales_series.sum())
    avg_sales = float(sales_series.mean())
    max_sales = float(sales_series.max())
    min_sales = float(sales_series.min())

    return {
        "total_sales": round(total_sales, 2),
        "avg_sales": round(avg_sales, 2),
        "max_sales": round(max_sales, 2),
        "min_sales": round(min_sales, 2),
    }


def detect_anomalies(data) -> List[Dict]:
    """Detect anomalies in sales using the IQR method."""
    df = _to_dataframe(data)

    q1 = df["sales"].quantile(0.25)
    q3 = df["sales"].quantile(0.75)
    iqr = q3 - q1

    if iqr == 0:
        return []

    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr

    anomalies = df[(df["sales"] < lower_bound) | (df["sales"] > upper_bound)].copy()
    anomalies = anomalies.sort_values("date")

    result: List[Dict] = []
    for row in anomalies.itertuples(index=False):
        result.append(
            {
                "date": row.date.date().isoformat(),
                "product": row.product,
                "category": row.category,
                "region": row.region,
                "sales": round(float(row.sales), 2),
                "units": int(row.units),
                "profit": round(float(row.profit), 2),
                "anomaly_type": "high" if row.sales > upper_bound else "low",
            }
        )

    return result
