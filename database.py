"""SQLite storage for saved analyses. All values are passed as parameters (no string-built SQL)."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS analyses (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name     TEXT NOT NULL,
    category         TEXT NOT NULL,
    description      TEXT NOT NULL,
    target_audience  TEXT NOT NULL,
    price            REAL NOT NULL,
    features         TEXT NOT NULL DEFAULT '',
    usp              TEXT NOT NULL DEFAULT '',
    competitors      TEXT NOT NULL DEFAULT '',
    mode             TEXT NOT NULL,
    model            TEXT NOT NULL DEFAULT '',
    purchase_score   INTEGER NOT NULL,
    interest_level   TEXT NOT NULL,
    positive         INTEGER NOT NULL,
    neutral          INTEGER NOT NULL,
    negative         INTEGER NOT NULL,
    verdict          TEXT NOT NULL,
    result_json      TEXT NOT NULL,
    meta_json        TEXT NOT NULL,
    created_at       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_analyses_created ON analyses(created_at DESC);
"""


class Database:
    def __init__(self, path: str):
        self.path = path
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._memory = sqlite3.connect(":memory:", check_same_thread=False) if path == ":memory:" else None
        if self._memory:
            self._memory.row_factory = sqlite3.Row
        with self._conn() as c:
            c.executescript(SCHEMA)

    def _conn(self):
        if self._memory:
            return _Keep(self._memory)
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        return _Close(conn)

    # ------------------------------------------------------------------ write
    def save(self, product: dict, result: dict, meta: dict) -> int:
        s, pi = result["sentiment"], result["purchase_interest"]
        with self._conn() as c:
            cur = c.execute(
                """INSERT INTO analyses (product_name, category, description, target_audience, price, features,
                   usp, competitors, mode, model, purchase_score, interest_level, positive, neutral, negative,
                   verdict, result_json, meta_json, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (product["name"], product["category"], product["description"], product["target_audience"],
                 product["price"], product.get("features", ""), product.get("usp", ""),
                 product.get("competitors", ""), meta.get("mode", "demo"), meta.get("model", ""),
                 pi["score"], pi["level"], s["positive"], s["neutral"], s["negative"],
                 result["recommendation"]["verdict"], json.dumps(result), json.dumps(meta),
                 datetime.now(timezone.utc).isoformat(timespec="seconds")))
            return cur.lastrowid

    def delete(self, analysis_id: int) -> bool:
        with self._conn() as c:
            return c.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,)).rowcount > 0

    # ------------------------------------------------------------------ read
    @staticmethod
    def _expand(row) -> dict:
        d = dict(row)
        d["result"] = json.loads(d.pop("result_json"))
        d["meta"] = json.loads(d.pop("meta_json"))
        return d

    def get(self, analysis_id: int):
        with self._conn() as c:
            row = c.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
        return self._expand(row) if row else None

    def list(self, search: str = "", category: str = "", limit: int = 200) -> list[dict]:
        sql = ("SELECT id, product_name, category, price, mode, purchase_score, interest_level, positive, "
               "neutral, negative, verdict, created_at FROM analyses WHERE 1=1")
        args: list = []
        if search:
            sql += " AND product_name LIKE ? ESCAPE '\\'"
            args.append("%" + search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%")
        if category:
            sql += " AND category = ?"
            args.append(category)
        sql += " ORDER BY created_at DESC, id DESC LIMIT ?"
        args.append(int(limit))
        with self._conn() as c:
            return [dict(r) for r in c.execute(sql, args).fetchall()]

    def stats(self) -> dict:
        with self._conn() as c:
            total = c.execute("SELECT COUNT(*) FROM analyses").fetchone()[0]
            if not total:
                return {"total": 0, "avg_score": 0, "avg_positive": 0, "avg_neutral": 0, "avg_negative": 0, "verdicts": {}, "categories": {},
                        "recent": [], "top": []}
            avg_score, avg_pos, avg_neu, avg_neg = c.execute(
                "SELECT AVG(purchase_score), AVG(positive), AVG(neutral), AVG(negative) FROM analyses").fetchone()
            verdicts = {r[0]: r[1] for r in c.execute("SELECT verdict, COUNT(*) FROM analyses GROUP BY verdict")}
            cats = {r[0]: r[1] for r in c.execute(
                "SELECT category, COUNT(*) FROM analyses GROUP BY category ORDER BY COUNT(*) DESC")}
        return {
            "total": total, "avg_score": round(avg_score or 0), "avg_positive": round(avg_pos or 0),
            "avg_neutral": round(avg_neu or 0), "avg_negative": round(avg_neg or 0),
            "verdicts": verdicts, "categories": cats,
            "recent": self.list(limit=6),
            "top": sorted(self.list(limit=200), key=lambda r: r["purchase_score"], reverse=True)[:8],
        }


class _Close:
    """Context manager: commit, then close (sqlite3's own `with` does not close)."""
    def __init__(self, conn): self.conn = conn
    def __enter__(self): return self.conn
    def __exit__(self, exc_type, *_):
        (self.conn.rollback if exc_type else self.conn.commit)()
        self.conn.close()


class _Keep:
    """Same for the shared in-memory connection used by tests (must stay open)."""
    def __init__(self, conn): self.conn = conn
    def __enter__(self): return self.conn
    def __exit__(self, exc_type, *_):
        (self.conn.rollback if exc_type else self.conn.commit)()
