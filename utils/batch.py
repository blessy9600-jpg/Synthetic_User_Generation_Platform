"""Batch analysis: read a CSV of products, validate each row and describe what happened. No Streamlit here."""
from __future__ import annotations

import csv
import io

from utils.validation import clean_form

MAX_ROWS = 25
MAX_BYTES = 256 * 1024
COLUMNS = ["name", "category", "description", "target_audience", "price", "features", "usp", "competitors"]
TEMPLATE = (",".join(COLUMNS) + "\n"
            '"PulseFit Smartwatch","Electronics & Gadgets","Budget smartwatch with heart-rate tracking and a 7-day '
            'battery for fitness beginners","Students and young professionals aged 18-30","4999",'
            '"Heart rate, GPS, 7-day battery","Hospital-grade tracking at a student price","boAt, Noise"\n')


class BatchError(ValueError):
    pass


def parse(data: bytes) -> list[dict]:
    """Return one dict per row: {'row': n, 'data': cleaned or None, 'errors': {...}}."""
    if len(data) > MAX_BYTES:
        raise BatchError("The file is too large (limit 256 KB).")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise BatchError("Save the file as CSV (UTF-8) and try again.") from exc
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise BatchError("The file is empty.")
    headers = {h.strip().lower(): h for h in reader.fieldnames if h}
    missing = [c for c in ("name", "category", "description", "target_audience", "price") if c not in headers]
    if missing:
        raise BatchError("Missing columns: " + ", ".join(missing) + ". Download the template to see the format.")
    rows = []
    for i, raw in enumerate(reader, start=2):
        if len(rows) >= MAX_ROWS:
            raise BatchError(f"Please upload at most {MAX_ROWS} products at a time.")
        record = {c: raw.get(headers[c], "") if c in headers else "" for c in COLUMNS}
        if not any(str(v).strip() for v in record.values()):
            continue
        data_row, errors = clean_form(record)
        rows.append({"row": i, "data": None if errors else data_row, "errors": errors})
    if not rows:
        raise BatchError("No products found in the file.")
    return rows
