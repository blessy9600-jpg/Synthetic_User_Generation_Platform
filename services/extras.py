"""Extra saved results for a report (competitor comparison, pricing insights) so the PDF can include them."""
from __future__ import annotations

import json

from services.store import connect, now

KINDS = ("competitors", "pricing")


def _init(c):
    c.execute("CREATE TABLE IF NOT EXISTS report_extras (report_id INTEGER NOT NULL, kind TEXT NOT NULL, "
              "payload TEXT NOT NULL, updated_at TEXT NOT NULL, PRIMARY KEY (report_id, kind))")


def save(db: str, report_id: int, kind: str, payload: dict) -> None:
    if kind not in KINDS:
        raise ValueError("Unknown kind.")
    with connect(db) as c:
        _init(c)
        c.execute("INSERT INTO report_extras (report_id, kind, payload, updated_at) VALUES (?,?,?,?) "
                  "ON CONFLICT(report_id, kind) DO UPDATE SET payload=excluded.payload, updated_at=excluded.updated_at",
                  (int(report_id), kind, json.dumps(payload, default=str), now()))


def get(db: str, report_id: int, kind: str):
    with connect(db) as c:
        _init(c)
        row = c.execute("SELECT payload FROM report_extras WHERE report_id=? AND kind=?", (int(report_id), kind)).fetchone()
    return json.loads(row["payload"]) if row else None


def remove(db: str, report_id: int) -> None:
    with connect(db) as c:
        _init(c)
        c.execute("DELETE FROM report_extras WHERE report_id=?", (int(report_id),))
