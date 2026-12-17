"""Report exports (PDF, JSON, CSV). Pure Python so it can be unit tested."""
from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path

from config import BASE_DIR
from services import pdf_report

REPORTS_DIR = BASE_DIR / "reports"


def slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", name or "").strip("_")[:40] or "report"


def filename(a: dict, ext: str) -> str:
    return f"SyntheticUsers_{slug(a['product_name'])}_{a['id']}.{ext}"


def pdf_bytes(a: dict, extras_data: dict | None = None) -> bytes:
    return pdf_report.build_pdf(a, extras_data)


def json_bytes(a: dict) -> bytes:
    payload = {k: a[k] for k in ("id", "product_name", "category", "price", "target_audience", "description",
                                 "features", "usp", "competitors", "created_at")}
    payload["result"], payload["meta"] = a["result"], a["meta"]
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")


def csv_bytes(a: dict) -> bytes:
    """A one-row summary that opens cleanly in Excel (UTF-8 with BOM)."""
    r = a["result"]
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Product", "Category", "Price", "Purchase interest score", "Level", "Positive %", "Neutral %",
                "Negative %", "Verdict", "Created"])
    w.writerow([_safe(a["product_name"]), _safe(a["category"]), a["price"], r["purchase_interest"]["score"],
                r["purchase_interest"]["level"], r["sentiment"]["positive"], r["sentiment"]["neutral"],
                r["sentiment"]["negative"], r["recommendation"]["verdict"], a["created_at"]])
    return ("﻿" + out.getvalue()).encode("utf-8")


def _safe(value: str) -> str:
    """Stop spreadsheet formula injection: a cell starting with = + - @ would run as a formula in Excel."""
    value = str(value)
    return "'" + value if value[:1] in "=+-@\t\r" else value


def save_pdf(a: dict, folder: Path = REPORTS_DIR, extras_data: dict | None = None) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / filename(a, "pdf")
    path.write_bytes(pdf_bytes(a, extras_data))
    return path
