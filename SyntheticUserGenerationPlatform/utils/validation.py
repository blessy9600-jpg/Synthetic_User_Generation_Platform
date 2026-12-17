"""Form cleaning and validation. Pure Python (no Streamlit), so it can be unit tested."""
from __future__ import annotations

import re

from config import CATEGORIES

LIMITS = {"name": 100, "description": 2000, "target_audience": 300, "features": 1000, "usp": 400, "competitors": 1000}
FIELDS = ("name", "category", "description", "target_audience", "price", "features", "usp", "competitors")
EXAMPLE = {
    "name": "PulseFit Smartwatch", "category": "Electronics & Gadgets",
    "description": "A budget smartwatch with heart-rate tracking, sleep analysis and a 7-day battery, "
                   "built for people who want to track fitness without paying for a premium brand.",
    "target_audience": "Students and young working professionals aged 18-30", "price": "4999",
    "features": "Heart-rate monitor, sleep tracking, GPS, 7-day battery, phone notifications",
    "usp": "Hospital-grade heart tracking at a student-friendly price",
    "competitors": "Noise ColorFit, boAt Wave, Amazfit Bip",
}


def clean_form(raw: dict) -> tuple[dict, dict]:
    """Return (clean data with price as float, errors by field). `raw` holds the widget values."""
    data = {k: re.sub(r"\s+", " ", str(raw.get(k, "") or "")).strip() for k in FIELDS}
    errors = {}
    for key, label in (("name", "Product name"), ("description", "Description"),
                       ("target_audience", "Target audience")):
        if not data[key]:
            errors[key] = f"{label} is required."
    for key, limit in LIMITS.items():
        if len(data[key]) > limit:
            errors[key] = f"Please keep this under {limit} characters."
    if data["category"] not in CATEGORIES:
        errors["category"] = "Please choose a category from the list."
    try:
        price = float(data["price"].replace(",", ""))
        if not 0 < price <= 100_000_000 or price != price:
            raise ValueError
        data["price"] = price
    except ValueError:
        errors["price"] = "Enter a price greater than 0 (numbers only)."
    return data, errors
