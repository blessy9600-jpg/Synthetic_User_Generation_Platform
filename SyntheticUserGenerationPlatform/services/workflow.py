"""Decision workflow for each report: status, owner and review notes."""
from __future__ import annotations

from services.store import connect, now

STATUSES = ("Draft", "In review", "Approved", "Rejected", "Launched")
SCHEMA = """
CREATE TABLE IF NOT EXISTS report_workflow (
    analysis_id INTEGER PRIMARY KEY, status TEXT NOT NULL DEFAULT 'Draft', owner TEXT NOT NULL DEFAULT '',
    updated_by TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS report_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT, analysis_id INTEGER NOT NULL, username TEXT NOT NULL,
    note TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_notes_analysis ON report_notes(analysis_id);
"""


def init(db_path) -> None:
    with connect(db_path) as c:
        c.executescript(SCHEMA)


def get(db_path, analysis_id: int) -> dict:
    init(db_path)
    with connect(db_path) as c:
        row = c.execute("SELECT * FROM report_workflow WHERE analysis_id = ?", (analysis_id,)).fetchone()
        notes = [dict(r) for r in c.execute(
            "SELECT username, note, created_at FROM report_notes WHERE analysis_id = ? ORDER BY id DESC",
            (analysis_id,))]
    base = dict(row) if row else {"analysis_id": analysis_id, "status": "Draft", "owner": "", "updated_by": "",
                                  "updated_at": ""}
    base["notes"] = notes
    return base


def set_status(db_path, analysis_id: int, status: str, actor: str, owner: str | None = None) -> None:
    if status not in STATUSES:
        raise ValueError("Unknown status.")
    init(db_path)
    with connect(db_path) as c:
        cur = c.execute("SELECT owner FROM report_workflow WHERE analysis_id = ?", (analysis_id,)).fetchone()
        keep = cur["owner"] if cur else actor
        c.execute("""INSERT INTO report_workflow (analysis_id, status, owner, updated_by, updated_at)
                     VALUES (?,?,?,?,?) ON CONFLICT(analysis_id) DO UPDATE SET status = excluded.status,
                     owner = excluded.owner, updated_by = excluded.updated_by, updated_at = excluded.updated_at""",
                  (analysis_id, status, owner if owner is not None else keep, actor, now()))


def add_note(db_path, analysis_id: int, username: str, note: str) -> None:
    note = " ".join(note.split())[:1000]
    if not note:
        raise ValueError("Write a note first.")
    init(db_path)
    with connect(db_path) as c:
        c.execute("INSERT INTO report_notes (analysis_id, username, note, created_at) VALUES (?,?,?,?)",
                  (analysis_id, username, note, now()))


def statuses(db_path) -> dict:
    """analysis_id -> status for every report that has one."""
    init(db_path)
    with connect(db_path) as c:
        return {r["analysis_id"]: r["status"] for r in c.execute("SELECT analysis_id, status FROM report_workflow")}


def remove(db_path, analysis_id: int) -> None:
    init(db_path)
    with connect(db_path) as c:
        c.execute("DELETE FROM report_workflow WHERE analysis_id = ?", (analysis_id,))
        c.execute("DELETE FROM report_notes WHERE analysis_id = ?", (analysis_id,))
