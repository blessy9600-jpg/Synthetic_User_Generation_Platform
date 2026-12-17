"""
Module 9 - Database Layer (SQLite)
==================================
Stores synthetic users, their feedback and every experiment, so results are kept
between runs and past experiments can be compared.

Tables (the first three are the notebook's tables, extended with extra columns):
    users        one row per synthetic user
    feedback     questions, answers and ratings for a user       (FOREIGN KEY -> users)
    experiments  one row per product test, with its status and result
    reactions    each user's rating, buy decision and reason for an experiment
    journeys     each step a user took in the shopping journey

Extras beyond the basic notebook version:
  * a database file in the project's data/ folder, created automatically
  * foreign keys switched on, with an index on every link
  * extra columns: gender, city, budget amount, interest, traits, timestamps
  * experiment life cycle: Created -> Running -> Completed / Failed
  * reactions and journeys tables, so a past experiment can be fully re-opened
  * helper functions to insert, list, read and delete experiments
  * run_select(): a read-only SQL console (only a single SELECT is allowed)
  * table_counts(), database_info() and backup_database()

Run it on its own:   python modules/module9_database.py
"""
import json
import os
import re
import sqlite3
import sys
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "synthetic_users.db"
SCHEMA_VERSION = 1
TABLES = ["users", "feedback", "experiments", "reactions", "journeys"]
STATUSES = ("Created", "Running", "Completed", "Failed")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    age INTEGER,
    occupation TEXT,
    budget TEXT,
    behavior TEXT,
    risk_taking TEXT,
    brand_loyalty TEXT,
    external_id TEXT,
    gender TEXT,
    city TEXT,
    city_tier INTEGER,
    budget_amount INTEGER,
    interest TEXT,
    price_sensitivity TEXT,
    technology_adoption TEXT,
    experiment_id INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (experiment_id) REFERENCES experiments(experiment_id)
);

CREATE TABLE IF NOT EXISTS feedback (
    feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    question TEXT,
    answer TEXT,
    rating INTEGER,
    experiment_id INTEGER,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (experiment_id) REFERENCES experiments(experiment_id)
);

CREATE TABLE IF NOT EXISTS experiments (
    experiment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product TEXT,
    number_of_users INTEGER,
    status TEXT,
    result TEXT,
    price INTEGER,
    category TEXT,
    tech_level TEXT,
    seed INTEGER,
    purchase_intent REAL,
    avg_rating REAL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    completed_at TEXT
);

CREATE TABLE IF NOT EXISTS reactions (
    reaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
    experiment_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    rating INTEGER,
    would_buy INTEGER,
    reason TEXT,
    FOREIGN KEY (experiment_id) REFERENCES experiments(experiment_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS journeys (
    journey_id INTEGER PRIMARY KEY AUTOINCREMENT,
    experiment_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    step_no INTEGER,
    step TEXT,
    passed INTEGER,
    reason TEXT,
    FOREIGN KEY (experiment_id) REFERENCES experiments(experiment_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE INDEX IF NOT EXISTS idx_users_experiment ON users(experiment_id);
CREATE INDEX IF NOT EXISTS idx_feedback_user ON feedback(user_id);
CREATE INDEX IF NOT EXISTS idx_feedback_experiment ON feedback(experiment_id);
CREATE INDEX IF NOT EXISTS idx_reactions_experiment ON reactions(experiment_id);
CREATE INDEX IF NOT EXISTS idx_journeys_experiment ON journeys(experiment_id);
"""


# --------------------------------------------------------------------------- connection
def _path(db_path=None) -> Path:
    return Path(db_path) if db_path else DEFAULT_DB_PATH


def connect(db_path=None) -> sqlite3.Connection:
    """Open the database (creating the folder if needed) with foreign keys switched on."""
    p = _path(db_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def session(db_path=None):
    """Open a connection, commit on success, roll back on error, always close."""
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def create_database(db_path=None, verbose=False) -> Path:
    """Create the database file and all tables (safe to call many times)."""
    with session(db_path) as conn:
        conn.executescript(SCHEMA)
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
    if verbose:
        print("Database and tables created successfully!")
    return _path(db_path)


# --------------------------------------------------------------------------- write
def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def insert_user(conn, persona: dict, experiment_id=None) -> int:
    """Save one synthetic user. Works with the basic notebook persona and the full persona."""
    psy = persona.get("psychology", {})
    cur = conn.execute(
        """INSERT INTO users (name, age, occupation, budget, behavior, risk_taking, brand_loyalty,
               external_id, gender, city, city_tier, budget_amount, interest, price_sensitivity,
               technology_adoption, experiment_id)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (persona.get("name"), persona.get("age"), persona.get("occupation"), persona.get("budget"),
         persona.get("behavior"), psy.get("risk_taking", persona.get("risk_taking")),
         psy.get("brand_loyalty", persona.get("brand_loyalty")), persona.get("user_id"),
         persona.get("gender"), persona.get("city"), persona.get("city_tier"),
         persona.get("budget_amount"), persona.get("interest"), psy.get("price_sensitivity"),
         psy.get("technology_adoption"), experiment_id))
    return cur.lastrowid


def insert_feedback(conn, user_id: int, question: str, answer: str, rating=None, experiment_id=None) -> int:
    cur = conn.execute(
        "INSERT INTO feedback (user_id, question, answer, rating, experiment_id) VALUES (?,?,?,?,?)",
        (user_id, question, answer, rating, experiment_id))
    return cur.lastrowid


def create_experiment(conn, product: str, number_of_users: int, seed=None, price=None,
                      category=None, tech_level=None, status="Created") -> int:
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    cur = conn.execute(
        """INSERT INTO experiments (product, number_of_users, status, price, category, tech_level, seed)
           VALUES (?,?,?,?,?,?,?)""",
        (product, number_of_users, status, price, category, tech_level, seed))
    return cur.lastrowid


def update_experiment(conn, experiment_id: int, status: str, result=None,
                      purchase_intent=None, avg_rating=None) -> None:
    """Move an experiment to a new status. A dict result is stored as JSON text."""
    if status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    if isinstance(result, (dict, list)):
        result = json.dumps(result, default=lambda o: o.item() if hasattr(o, "item") else str(o))
    done = _now() if status in ("Completed", "Failed") else None
    conn.execute(
        """UPDATE experiments SET status=?, result=COALESCE(?, result),
               purchase_intent=COALESCE(?, purchase_intent), avg_rating=COALESCE(?, avg_rating),
               completed_at=COALESCE(?, completed_at) WHERE experiment_id=?""",
        (status, result, purchase_intent, avg_rating, done, experiment_id))


def insert_reaction(conn, experiment_id: int, user_id: int, rating, would_buy, reason) -> int:
    cur = conn.execute(
        "INSERT INTO reactions (experiment_id, user_id, rating, would_buy, reason) VALUES (?,?,?,?,?)",
        (experiment_id, user_id, int(rating), int(bool(would_buy)), reason))
    return cur.lastrowid


def insert_journey(conn, experiment_id: int, user_id: int, steps: list) -> None:
    """steps: list of {"step", "passed", "reason"} (Module 7 outcome) or plain step names."""
    rows = []
    for i, s in enumerate(steps, start=1):
        if isinstance(s, dict):
            rows.append((experiment_id, user_id, i, s["step"], int(bool(s["passed"])), s.get("reason")))
        else:
            rows.append((experiment_id, user_id, i, str(s), 1, None))
    conn.executemany(
        "INSERT INTO journeys (experiment_id, user_id, step_no, step, passed, reason) VALUES (?,?,?,?,?,?)",
        rows)


def delete_experiment(conn, experiment_id: int) -> None:
    """Delete an experiment together with its users, feedback, reactions and journeys."""
    for table in ("journeys", "reactions", "feedback"):
        conn.execute(f"DELETE FROM {table} WHERE experiment_id = ?", (experiment_id,))
    conn.execute("DELETE FROM users WHERE experiment_id = ?", (experiment_id,))
    conn.execute("DELETE FROM experiments WHERE experiment_id = ?", (experiment_id,))


# --------------------------------------------------------------------------- read
def query_df(conn, sql: str, params=()) -> pd.DataFrame:
    cur = conn.execute(sql, params)
    cols = [c[0] for c in cur.description]
    return pd.DataFrame([tuple(r) for r in cur.fetchall()], columns=cols)


def list_experiments(conn) -> pd.DataFrame:
    return query_df(conn, """SELECT experiment_id, product, price, category, tech_level, number_of_users,
                                    seed, status, purchase_intent, avg_rating, created_at, completed_at
                             FROM experiments ORDER BY experiment_id DESC""")


def get_experiment(conn, experiment_id: int):
    row = conn.execute("SELECT * FROM experiments WHERE experiment_id = ?", (experiment_id,)).fetchone()
    if row is None:
        return None
    out = dict(row)
    if out.get("result"):
        try:
            out["result"] = json.loads(out["result"])
        except json.JSONDecodeError:
            pass
    return out


def get_users(conn, experiment_id=None) -> pd.DataFrame:
    if experiment_id is None:
        return query_df(conn, "SELECT * FROM users ORDER BY user_id")
    return query_df(conn, "SELECT * FROM users WHERE experiment_id = ? ORDER BY user_id", (experiment_id,))


def get_feedback(conn, experiment_id=None, user_id=None) -> pd.DataFrame:
    sql = """SELECT f.feedback_id, f.experiment_id, f.user_id, u.name, u.occupation,
                    f.question, f.answer, f.rating, f.created_at
             FROM feedback f LEFT JOIN users u ON u.user_id = f.user_id WHERE 1=1"""
    params = []
    if experiment_id is not None:
        sql += " AND f.experiment_id = ?"
        params.append(experiment_id)
    if user_id is not None:
        sql += " AND f.user_id = ?"
        params.append(user_id)
    return query_df(conn, sql + " ORDER BY f.feedback_id", params)


def get_reactions(conn, experiment_id: int) -> pd.DataFrame:
    return query_df(conn, """SELECT r.user_id, u.external_id, u.name, u.age, u.occupation, u.budget,
                                    u.budget_amount, u.price_sensitivity, u.interest, u.behavior,
                                    r.rating, r.would_buy, r.reason
                             FROM reactions r JOIN users u ON u.user_id = r.user_id
                             WHERE r.experiment_id = ? ORDER BY r.user_id""", (experiment_id,))


def get_journey_funnel(conn, experiment_id: int) -> pd.DataFrame:
    """For the six main steps: how many users reached each step and how many passed it."""
    df = query_df(conn, """SELECT step, COUNT(*) AS reached, SUM(passed) AS passed
                           FROM journeys WHERE experiment_id = ? GROUP BY step""", (experiment_id,))
    return df


def table_counts(conn) -> dict:
    return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in TABLES}


def database_info(db_path=None) -> dict:
    p = _path(db_path)
    if not p.exists():
        return {"path": str(p), "exists": False, "size_kb": 0, "counts": {t: 0 for t in TABLES}}
    with session(p) as conn:
        counts = table_counts(conn)
    return {"path": str(p), "exists": True, "size_kb": round(p.stat().st_size / 1024, 1), "counts": counts}


def run_select(conn, sql: str, limit: int = 500) -> pd.DataFrame:
    """
    Read-only SQL console. Only ONE statement starting with SELECT is accepted, and the
    database is switched to read-only for the call, so nothing can be changed.
    """
    text = sql.strip().rstrip(";").strip()
    if not text.lower().startswith("select"):
        raise ValueError("Only SELECT queries are allowed.")
    if ";" in text:
        raise ValueError("Only one statement is allowed.")
    if re.search(r"\b(attach|pragma|load_extension)\b", text, re.IGNORECASE):
        raise ValueError("This keyword is not allowed in the console.")
    conn.execute("PRAGMA query_only = ON")
    try:
        cur = conn.execute(f"SELECT * FROM ({text}) LIMIT {int(limit)}")
        cols = [c[0] for c in cur.description]
        return pd.DataFrame([tuple(r) for r in cur.fetchall()], columns=cols)
    finally:
        conn.execute("PRAGMA query_only = OFF")


def backup_database(dest_path, db_path=None) -> Path:
    """Write a consistent copy of the database to dest_path."""
    dest = Path(dest_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    src = connect(db_path)
    try:
        target = sqlite3.connect(str(dest))
        try:
            src.backup(target)
        finally:
            target.close()
    finally:
        src.close()
    return dest


if __name__ == "__main__":
    import tempfile

    print("--- Module 9: Database Layer ---")
    demo = Path(tempfile.gettempdir()) / "synthetic_users_demo.db"
    if demo.exists():
        demo.unlink()
    create_database(demo, verbose=True)

    from modules.module1_persona import generate_population  # noqa: E402

    with session(demo) as conn:
        eid = create_experiment(conn, "Smartwatch", 3, seed=1, price=5000,
                                category="Technology", tech_level="High", status="Running")
        for p in generate_population(3, seed=1):
            uid = insert_user(conn, p, eid)
            insert_feedback(conn, uid, "What is your shopping budget?", f"My budget is Rs.{p['budget_amount']:,}.",
                            None, eid)
        update_experiment(conn, eid, "Completed", {"note": "demo"}, purchase_intent=33.3, avg_rating=3.1)
    with session(demo) as conn:
        print("Row counts:", table_counts(conn))
        print(list_experiments(conn).to_string(index=False))
        print(run_select(conn, "SELECT occupation, COUNT(*) AS users FROM users GROUP BY occupation").to_string(index=False))
    demo.unlink()
