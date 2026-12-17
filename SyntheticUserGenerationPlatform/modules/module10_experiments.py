"""
Module 10 - Simulation Toolkit and Experiment Manager
=====================================================
Part A  Session-4 toolkit (the notebook functions):
        generate_persona(), generate_multiple_personas(count), simulate_interview(persona, question),
        simulate_product_testing(persona, features), simulate_journey(persona)
        They are rule-based and keyword-based, ready to be upgraded with an LLM later.

Part B  Experiment manager: run a product test, save the users, feedback, reactions and
        journeys to the database (Module 9), and re-open, compare or verify it later.

Extras beyond the basic notebook version:
  * every toolkit function accepts personas from the notebook AND from the full platform
    (behavior names are matched ignoring upper/lower case)
  * generate_multiple_personas() accepts a seed
  * simulate_interview() also handles Value focused customers
  * experiment life cycle (Created -> Running -> Completed / Failed) and automatic Failed status
  * store_experiment(): saves a finished simulation without running it again
  * rerun_and_verify(): re-runs a saved experiment with its seed and checks the result is identical
  * compare_experiments() and experiment_report()

Run it on its own:   python modules/module10_experiments.py
"""
import json
import os
import random
import sys
import tempfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules import module9_database as db  # noqa: E402
from modules.module5_interview import generate_answer  # noqa: E402
from modules.module6_product_testing import make_product  # noqa: E402
from modules.module8_agents import population_orchestrator  # noqa: E402

# ============================================================================
# Part A - Session-4 toolkit
# ============================================================================
OCCUPATIONS = ["Student", "Engineer", "Teacher", "Business Owner", "Homemaker"]
BEHAVIOR_TYPES = ["Price Conscious", "Convenience Focused", "Quality Focused", "Technology Focused"]
RISK_LEVELS = ["Low", "Medium", "High"]


# (youngest, most common, oldest) age per occupation, so the notebook personas are believable too.
_AGE_RANGES = {"Student": (18, 21, 26), "Engineer": (22, 29, 55), "Teacher": (23, 36, 60),
               "Business Owner": (25, 41, 62), "Homemaker": (25, 40, 60)}


def generate_persona(rng=None):
    """One persona in the notebook format. The age fits the occupation (no 24-year-old business owner at 60 ...)."""
    rng = rng or random
    occupation = rng.choice(OCCUPATIONS)
    low, mode, high = _AGE_RANGES[occupation]
    return {
        "name": f"User_{rng.randint(1000, 9999)}",
        "age": int(round(rng.triangular(low, high, mode))),
        "occupation": occupation,
        "budget": rng.choice(["Low", "Medium", "High"]),
        "behavior": rng.choice(BEHAVIOR_TYPES),
        "risk_taking": rng.choice(RISK_LEVELS),
        "brand_loyalty": rng.choice(RISK_LEVELS),
    }


def generate_multiple_personas(count, seed=None):
    """A list of notebook-format personas. A seed gives the same list again."""
    rng = random.Random(seed) if seed is not None else random
    return [generate_persona(rng) for _ in range(count)]


def _kind(persona) -> str:
    """Normalise the behavior name: price / convenience / quality / value / technology."""
    b = str(persona.get("behavior", "")).lower()
    for key in ("price", "convenience", "quality", "value"):
        if key in b:
            return key
    return "technology"


def simulate_interview(persona, question):
    """Answer a question according to the persona's behavior."""
    answers = {
        "price": "I prefer affordable products and discounts.",
        "convenience": "I prefer simple and convenient services.",
        "quality": "I prefer reliable and high-quality products.",
        "value": "I prefer products that give good value for the money.",
        "technology": "I prefer modern technology and innovative features.",
    }
    return {"user": persona["name"], "question": question, "answer": answers[_kind(persona)]}


_KEYWORDS = {
    "price": ("discount", "free"),
    "convenience": ("delivery", "easy"),
    "quality": ("quality", "reliable"),
    "value": ("quality", "warranty", "review"),
    "technology": ("ai", "technology"),
}


def simulate_product_testing(persona, features):
    """Rate each feature: 5 if it matches what the persona cares about, otherwise 3."""
    kind = _kind(persona)
    results = []
    for feature in features:
        text = feature.lower()
        rating = 5 if any(k in text for k in _KEYWORDS[kind]) else 3
        results.append({"user": persona["name"], "feature": feature, "rating": rating})
    return results


def simulate_journey(persona):
    """The Session-4 shopping journey, adjusted by behavior."""
    journey = ["Open Application", "Explore Products", "Select Product",
               "Add to Cart", "Checkout", "Payment"]
    kind = _kind(persona)
    if kind == "price":
        journey.insert(2, "Check Discounts")
    elif kind == "quality":
        journey.insert(2, "Check Product Reviews")
    return journey


# ============================================================================
# Part B - Experiment manager
# ============================================================================
def store_experiment(conn, product, n, seed, users, reactions, outcomes, analytics) -> int:
    """
    Save a finished simulation (users, feedback, reactions, journeys, summary) to the database.
    Returns the experiment id. Call inside a db.session() so it commits or rolls back as one unit.
    """
    eid = db.create_experiment(conn, product["name"], n, seed, product["price"],
                               product["category"], product["tech_level"], status="Running")
    reaction_rows = reactions.to_dict("records")
    for user, reaction, outcome in zip(users, reaction_rows, outcomes):
        uid = db.insert_user(conn, user, eid)
        db.insert_feedback(conn, uid, f"What do you think of {product['name']} at Rs.{product['price']:,}?",
                           reaction["reason"], reaction["rating"], eid)
        db.insert_feedback(conn, uid, "What do you expect from this product?",
                           generate_answer("What do you expect from this product?", user), None, eid)
        db.insert_reaction(conn, eid, uid, reaction["rating"], reaction["would_buy"], reaction["reason"])
        db.insert_journey(conn, eid, uid, outcome)

    funnel = analytics.get("funnel")
    summary = {
        "purchase_intent": analytics["purchase_intent"],
        "average_rating": analytics["average_rating"],
        "estimated_buyers": int(reactions["would_buy"].sum()),
        "drop_step": analytics.get("drop_step"),
        "insights": analytics.get("insights", []),
        "funnel": funnel.to_dict("records") if funnel is not None else [],
    }
    db.update_experiment(conn, eid, "Completed", summary,
                         purchase_intent=analytics["purchase_intent"], avg_rating=analytics["average_rating"])
    return eid


def run_experiment(product, n=100, seed=42, db_path=None, save=True) -> dict:
    """
    Run a full product test with the multi-agent pipeline (Module 8) and save it.
    Returns the pipeline result plus "experiment_id".
    """
    db.create_database(db_path)
    result = population_orchestrator(product, n, seed)
    result["experiment_id"] = None
    if save:
        with db.session(db_path) as conn:
            result["experiment_id"] = store_experiment(conn, product, n, seed, result["users"],
                                                       result["reactions"], result["outcomes"],
                                                       result["analytics"])
    return result


def run_experiment_safe(product, n=100, seed=42, db_path=None) -> dict:
    """Like run_experiment(), but if anything fails the experiment is saved with status Failed."""
    db.create_database(db_path)
    with db.session(db_path) as conn:
        eid = db.create_experiment(conn, product["name"], n, seed, product["price"],
                                   product["category"], product["tech_level"], status="Running")
    try:
        result = population_orchestrator(product, n, seed)
        with db.session(db_path) as conn:
            db.delete_experiment(conn, eid)
            result["experiment_id"] = store_experiment(conn, product, n, seed, result["users"],
                                                       result["reactions"], result["outcomes"],
                                                       result["analytics"])
        return result
    except Exception as err:
        with db.session(db_path) as conn:
            db.update_experiment(conn, eid, "Failed", {"error": str(err)})
        raise


def rerun_and_verify(experiment_id, db_path=None) -> dict:
    """
    Re-run a saved experiment with the same product and seed and compare the result with what
    was stored. Identical results show the simulation is reproducible.
    """
    with db.session(db_path) as conn:
        exp = db.get_experiment(conn, experiment_id)
    if exp is None:
        raise ValueError(f"No experiment with id {experiment_id}.")
    product = make_product(exp["product"], exp["price"], exp["category"], exp["tech_level"])
    fresh = population_orchestrator(product, exp["number_of_users"], exp["seed"])
    new_intent = fresh["analytics"]["purchase_intent"]
    new_rating = fresh["analytics"]["average_rating"]
    return {
        "experiment_id": experiment_id,
        "stored_intent": exp["purchase_intent"], "new_intent": float(new_intent),
        "stored_rating": exp["avg_rating"], "new_rating": float(new_rating),
        "identical": bool(exp["purchase_intent"] == new_intent and exp["avg_rating"] == new_rating),
    }


def compare_experiments(conn, experiment_ids) -> pd.DataFrame:
    """Side-by-side table of the chosen experiments (with a revenue index)."""
    df = db.list_experiments(conn)
    df = df[df["experiment_id"].isin(list(experiment_ids))].copy()
    df["buyers"] = (df["purchase_intent"] / 100 * df["number_of_users"]).round().astype("Int64")
    df["revenue_index"] = df["price"] * df["buyers"]
    return df.sort_values("experiment_id").reset_index(drop=True)


def experiment_report(conn, experiment_id) -> str:
    """Plain-text summary of a saved experiment."""
    exp = db.get_experiment(conn, experiment_id)
    if exp is None:
        return f"No experiment with id {experiment_id}."
    res = exp["result"] if isinstance(exp["result"], dict) else {}
    lines = [
        f"EXPERIMENT #{exp['experiment_id']}: {exp['product']}",
        f"Price Rs.{exp['price']:,} | {exp['category']} | technology {exp['tech_level']}",
        f"Customers: {exp['number_of_users']} | seed {exp['seed']} | status {exp['status']}",
        f"Created: {exp['created_at']} | completed: {exp['completed_at']}",
        "",
        f"Purchase intent: {exp['purchase_intent']}%   Average rating: {exp['avg_rating']} / 5",
    ]
    if res.get("drop_step"):
        lines.append(f"Most customers leave at: {res['drop_step']}")
    lines += ["", "Insights:"] + [f"- {i}" for i in res.get("insights", [])]
    return "\n".join(lines)


if __name__ == "__main__":
    print("--- Module 10: Simulation Toolkit and Experiment Manager ---")
    people = generate_multiple_personas(4, seed=3)
    print("Part A - toolkit")
    for p in people:
        print(f"  {p['name']} ({p['occupation']}, {p['behavior']})")
        print("    interview:", simulate_interview(p, "What do you prefer?")["answer"])
        print("    features :", [r["rating"] for r in simulate_product_testing(
            p, ["Discount Offers", "Fast Delivery", "Quality Checks", "AI Assistant"])])
        print("    journey  :", simulate_journey(p))

    print("\nPart B - experiment manager (temporary database)")
    tmp = Path(tempfile.gettempdir()) / "module10_demo.db"
    if tmp.exists():
        tmp.unlink()
    product = make_product("Smartwatch", 5000, "Technology", "High")
    out = run_experiment(product, 50, 42, tmp)
    eid = out["experiment_id"]
    print("  saved experiment id:", eid)
    with db.session(tmp) as conn:
        print(experiment_report(conn, eid))
        print("  row counts:", db.table_counts(conn))
    print("  re-run check:", rerun_and_verify(eid, tmp))
    tmp.unlink()
