from __future__ import annotations

from datetime import date, timedelta
from typing import List

import numpy as np


# 10 products distributed across 3 categories.
PRODUCTS = [
    {
        "product": "Laptop Pro 14",
        "category": "Electronics",
        "base_price": 1250.0,
        "base_units": 3.8,
        "base_margin": 0.24,
    },
    {
        "product": "Smartphone X",
        "category": "Electronics",
        "base_price": 780.0,
        "base_units": 6.5,
        "base_margin": 0.21,
    },
    {
        "product": "Wireless Headphones",
        "category": "Electronics",
        "base_price": 155.0,
        "base_units": 12.0,
        "base_margin": 0.30,
    },
    {
        "product": "4K Monitor 27",
        "category": "Electronics",
        "base_price": 430.0,
        "base_units": 5.0,
        "base_margin": 0.26,
    },
    {
        "product": "Office Chair Ergo",
        "category": "Home",
        "base_price": 290.0,
        "base_units": 4.2,
        "base_margin": 0.33,
    },
    {
        "product": "Air Purifier Plus",
        "category": "Home",
        "base_price": 220.0,
        "base_units": 5.4,
        "base_margin": 0.31,
    },
    {
        "product": "Coffee Maker Pro",
        "category": "Home",
        "base_price": 145.0,
        "base_units": 7.5,
        "base_margin": 0.34,
    },
    {
        "product": "Running Shoes",
        "category": "Sports",
        "base_price": 120.0,
        "base_units": 10.8,
        "base_margin": 0.37,
    },
    {
        "product": "Yoga Mat Premium",
        "category": "Sports",
        "base_price": 48.0,
        "base_units": 16.0,
        "base_margin": 0.40,
    },
    {
        "product": "Fitness Tracker",
        "category": "Sports",
        "base_price": 99.0,
        "base_units": 11.0,
        "base_margin": 0.35,
    },
]

REGIONS = ["North", "South", "East", "West", "Central"]

REGION_DEMAND_FACTOR = {
    "North": 1.06,
    "South": 0.98,
    "East": 1.03,
    "West": 1.08,
    "Central": 1.00,
}

CATEGORY_DEMAND_FACTOR = {
    "Electronics": 1.00,
    "Home": 0.92,
    "Sports": 1.10,
}

# Monday=0 ... Sunday=6
WEEKDAY_FACTOR = np.array([0.94, 0.97, 1.00, 1.03, 1.10, 1.18, 1.06])


def generate_sales_data(days: int = 30) -> List[dict]:
    """Generate realistic synthetic sales data for dashboard demos.

    A record is produced for each (day, product, region) combination with:
    date, product, category, region, sales, units, profit.
    """
    if days <= 0:
        raise ValueError("days must be greater than 0")

    rng = np.random.default_rng()
    start_date = date.today() - timedelta(days=days - 1)
    data: List[dict] = []

    for day_offset in range(days):
        current_date = start_date + timedelta(days=day_offset)
        day_of_week = current_date.weekday()
        yearly_seasonality = 1.0 + 0.08 * np.sin(
            (2.0 * np.pi * current_date.timetuple().tm_yday) / 365.25
        )

        for product in PRODUCTS:
            base_units = product["base_units"]
            base_price = product["base_price"]
            base_margin = product["base_margin"]
            category = product["category"]

            category_factor = CATEGORY_DEMAND_FACTOR[category]
            weekday_factor = float(WEEKDAY_FACTOR[day_of_week])

            for region in REGIONS:
                region_factor = REGION_DEMAND_FACTOR[region]
                noise = rng.normal(1.0, 0.10)

                demand_index = (
                    weekday_factor * yearly_seasonality * category_factor * region_factor * noise
                )

                expected_units = max(1.0, base_units * demand_index)
                units = int(max(1, rng.poisson(lam=expected_units)))

                price_noise = rng.normal(1.0, 0.06)
                demand_price_adjustment = 1.0 + 0.08 * (demand_index - 1.0)
                unit_price = base_price * price_noise * demand_price_adjustment
                unit_price = max(unit_price, base_price * 0.62)

                sales = float(units * unit_price)

                margin_noise = rng.normal(0.0, 0.025)
                region_margin_adjustment = -0.01 if region in {"North", "West"} else 0.0
                margin = base_margin + margin_noise + region_margin_adjustment
                margin = float(np.clip(margin, 0.08, 0.48))

                profit = sales * margin

                data.append(
                    {
                        "date": current_date.isoformat(),
                        "product": product["product"],
                        "category": category,
                        "region": region,
                        "sales": round(sales, 2),
                        "units": units,
                        "profit": round(profit, 2),
                    }
                )

    return data
