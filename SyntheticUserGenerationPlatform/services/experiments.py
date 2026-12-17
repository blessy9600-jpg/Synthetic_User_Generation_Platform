"""
Saves each analysis's synthetic-customer experiment with Modules 9 and 10 (SQLite + experiment manager).

The experiment holds every simulated customer, their feedback, reactions and journey steps, in the same
database file as the reports. It is optional: a failure here never blocks an analysis.
"""
from __future__ import annotations

import logging

from modules import module9_database as db
from modules import module10_experiments as m10

log = logging.getLogger("synthetic_user_platform")


def save(db_path: str, sim: dict) -> int | None:
    """Store the simulation as an experiment and return its id (None if skipped or failed)."""
    if db_path == ":memory:":
        return None
    try:
        db.create_database(db_path)
        with db.session(db_path) as conn:
            return m10.store_experiment(conn, sim["product"], sim["n"], sim["seed"], sim["users"],
                                        sim["df"], sim["outcomes"], sim["analytics"])
    except Exception:  # noqa: BLE001 - saving the experiment must never block the report
        log.exception("Could not save the simulation experiment")
        return None


def delete(db_path: str, experiment_id) -> None:
    if db_path == ":memory:" or not experiment_id:
        return
    try:
        with db.session(db_path) as conn:
            db.delete_experiment(conn, int(experiment_id))
    except Exception:  # noqa: BLE001
        log.exception("Could not delete experiment %s", experiment_id)


def counts(db_path: str) -> dict:
    """Row counts of the Module 9 tables (shown on the About page)."""
    if db_path == ":memory:":
        return {}
    try:
        db.create_database(db_path)
        with db.session(db_path) as conn:
            return db.table_counts(conn)
    except Exception:  # noqa: BLE001
        return {}
