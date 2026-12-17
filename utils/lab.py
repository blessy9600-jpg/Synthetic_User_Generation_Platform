"""Thin, UI-free wrappers that expose the original modules (3, 5, 6A, 7, 8, 9, 10) to the Module Lab page.
The algorithms stay in modules/; nothing is re-implemented here."""
from __future__ import annotations

import random

import pandas as pd

from config import Config
from modules import module1_persona as m1
from modules import module2_behavior as m2
from modules import module3_memory as m3
from modules import module4_psychology as m4
from modules import module5_interview as m5
from modules import module6_product_testing as m6
from modules import module7_journey as m7
from modules import module8_agents as m8
from modules import module9_database as m9
from modules import module10_experiments as m10

DB = Config.DATABASE


def make_user(seed: int) -> dict:
    """One full synthetic user: persona (M1) + behaviour (M2) + psychology (M4)."""
    persona = m1.generate_population(1, seed=seed)[0]
    return m4.attach_psychology(m2.generate_behavior(persona), random.Random(seed))


def interview(user: dict, questions: list[str], price: float | None = None) -> dict:
    """Interview a user (M5), keep the answers in memory (M3) and optionally check a price against the stated budget."""
    memory = m3.UserMemory(user.get("user_id"))
    transcript = m5.run_interview(user, questions or None, memory)
    out = {"transcript": transcript, "memory": memory.show_memory(), "budget": memory.get_budget()}
    if price:
        out["consistency"] = memory.check_purchase_consistency(price)
    return out


def survey(n: int, question: str, seed: int) -> list[dict]:
    """Ask the same question to n users (M5 run_survey)."""
    users = [m4.attach_psychology(m2.generate_behavior(p), random.Random(seed))
             for p in m1.generate_population(n, seed=seed)]
    return m5.run_survey(users, question)


def feature_summary(features: list[str], n: int, seed: int) -> pd.DataFrame:
    """Average 1-5 rating per feature (M6 Part A) and the simulated users' counts."""
    users = [m4.attach_psychology(m2.generate_behavior(p), random.Random(seed))
             for p in m1.generate_population(n, seed=seed)]
    df = m6.test_features_population(users, features, seed=seed)
    out = df.groupby("feature")["rating"].agg(["mean", "count"]).round(2).reset_index()
    out.columns = ["Feature", "Average rating", "Users"]
    return out.sort_values("Average rating", ascending=False).reset_index(drop=True)


def journey(user: dict, product: dict, seed: int) -> dict:
    """Journey steps (M7) and the walk-through outcome for a product."""
    rng = random.Random(seed)
    reaction = m6.evaluate_product(product, user, rng=rng)
    return {"steps": m7.simulate_journey(user), "outcome": m7.simulate_journey_with_outcome(user, product, rng, reaction),
            "reaction": reaction}


def one_user_pipeline(product: dict | None, seed: int) -> dict:
    return m8.main_orchestrator(product, seed)


def population_pipeline(product: dict, n: int, seed: int) -> tuple[dict, str]:
    result = m8.population_orchestrator(product, n, seed)
    return result, m8.build_report(product, result)


def product(name: str, price: int, category: str, tech_level: str) -> dict:
    return m6.make_product(name, price, category, tech_level)


# ---- Modules 9 and 10 (database + experiments), always on the app's own database file ----
def counts() -> dict:
    m9.create_database(DB)
    with m9.session(DB) as conn:
        return m9.table_counts(conn)


def experiments_table() -> pd.DataFrame:
    m9.create_database(DB)
    with m9.session(DB) as conn:
        return m9.list_experiments(conn)


def run_experiment(prod: dict, n: int, seed: int) -> dict:
    return m10.run_experiment_safe(prod, n, seed, DB)


def experiment_text(experiment_id: int) -> str:
    with m9.session(DB) as conn:
        return m10.experiment_report(conn, experiment_id)


def verify(experiment_id: int) -> dict:
    return m10.rerun_and_verify(experiment_id, DB)


def compare(ids: list[int]) -> pd.DataFrame:
    with m9.session(DB) as conn:
        return m10.compare_experiments(conn, ids)


def remove_experiment(experiment_id: int) -> None:
    with m9.session(DB) as conn:
        m9.delete_experiment(conn, int(experiment_id))


def select(sql: str) -> pd.DataFrame:
    with m9.session(DB) as conn:
        return m9.run_select(conn, sql)


# ---- Modules 1, 2, 4 (population) and Module 10 Part A (toolkit) ----
def population(n: int, seed: int) -> list[dict]:
    """n full users: persona (M1) + behaviour (M2) + psychology (M4)."""
    rng = random.Random(seed)
    return [m4.attach_psychology(m2.generate_behavior(p), rng) for p in m1.generate_population(n, seed=seed)]


def population_frame(users: list[dict]) -> pd.DataFrame:
    rows = []
    for u in users:
        row = {k: u[k] for k in ("user_id", "name", "age", "gender", "occupation", "interest", "budget", "budget_amount",
                                 "city", "city_tier", "behavior", "shopping_channel", "decision_style",
                                 "delivery_preference")}
        row.update({f"psy_{k}": v for k, v in u["psychology"].items()})
        row["psychology_summary"] = u["psychology_summary"]
        rows.append(row)
    return pd.DataFrame(rows)


def population_json(users: list[dict]) -> bytes:
    """Module 1 save_population(), returned as bytes for a download."""
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "population.json"
        m1.save_population(users, path)
        return path.read_bytes()


def load_population_bytes(data: bytes) -> list[dict]:
    """Module 1 load_population() for an uploaded JSON file."""
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "population.json"
        path.write_bytes(data)
        users = m1.load_population(path)
    if not isinstance(users, list) or not all(isinstance(u, dict) and "user_id" in u and "occupation" in u for u in users):
        raise ValueError("This file does not look like a saved population.")
    return users


def psychology_info(user: dict) -> dict:
    psy = user["psychology"]
    return {"description": m4.describe_psychology(psy), "scores": m4.psychology_scores(psy)}


def toolkit(count: int, seed: int, question: str, features: list[str]) -> list[dict]:
    """Module 10 Part A: notebook-format personas, interview answer, feature ratings and journey for each."""
    out = []
    for p in m10.generate_multiple_personas(count, seed):
        out.append({"persona": p, "interview": m10.simulate_interview(p, question),
                    "features": m10.simulate_product_testing(p, features), "journey": m10.simulate_journey(p)})
    return out


# ---- Module 6 Parts B and C, Module 7 funnel, Module 9 info/backup ----
def product_test(prod: dict, n: int, seed: int) -> dict:
    df = m6.run_simulation(prod, n=n, seed=seed)
    return {"df": df, "intent": m6.purchase_intent(df), "rating": m6.average_rating(df),
            "by_occupation": m6.breakdown(df, "occupation"), "by_budget": m6.breakdown(df, "budget"),
            "by_sensitivity": m6.breakdown(df, "price_sensitivity"), "insights": m6.generate_insights(df, prod)}


def price_sweep(prod: dict, prices: list[int], n: int, seed: int) -> pd.DataFrame:
    return m6.price_sweep(prod, prices, n=n, seed=seed)


def journey_funnel(outcomes: list) -> dict:
    return {"funnel": m7.journey_funnel(outcomes), "drop_step": m7.most_common_drop_step(outcomes)}


def database_info() -> dict:
    m9.create_database(DB)  # the file may exist with only account tables
    return m9.database_info(DB)


def backup_bytes() -> bytes:
    """A consistent copy of the whole database file (Module 9 backup_database)."""
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as d:
        dest = Path(d) / "backup.db"
        m9.backup_database(dest, DB)
        return dest.read_bytes()
