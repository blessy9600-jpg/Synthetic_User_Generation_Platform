"""
Module 6 - Product Testing Simulation and Results Analysis
==========================================================
Part A  Feature testing: synthetic users rate each feature from 1 to 5.
Part B  Product testing: a company enters a product (name, price, category,
        technology level). Every user gives a rating (1-5), says whether they
        would buy it, and explains why.
Part C  Analysis: purchase intent, average rating, and breakdowns by occupation,
        budget and price sensitivity, plus plain-language insights.

Run it on its own:   python modules/module6_product_testing.py
"""
import os
import random
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.module1_persona import generate_population  # noqa: E402
from modules.module2_behavior import generate_behavior  # noqa: E402
from modules.module3_memory import UserMemory  # noqa: E402
from modules.module4_psychology import attach_psychology  # noqa: E402

CATEGORIES = ["Technology", "Shopping", "Education", "Finance", "Healthcare"]
TECH_LEVELS = ["Low", "Medium", "High"]
_LEVEL = {"Low": 0, "Medium": 1, "High": 2}

FEATURES = ["Free Delivery", "Cash on Delivery", "AI Recommendations", "Quality Guarantee"]

# ----------------------------------------------------------------------------
# Part A - feature testing
# ----------------------------------------------------------------------------
FEATURE_FIT = {
    "Free Delivery": {"Convenience focused": 1.2, "Price conscious": 1.0},
    "Cash on Delivery": {"Price conscious": 0.8, "Convenience focused": 0.4},
    "AI Recommendations": {"Technology focused": 1.5, "Value focused": 0.3},
    "Quality Guarantee": {"Quality focused": 1.5, "Value focused": 0.6},
}


def test_features(features=None, persona=None, rng=None):
    """
    Rate each feature from 1 to 5.
    Without a persona the rating is random (the basic version). With a persona
    the rating is nudged by their behavior.
    """
    rng = rng or random.Random()
    features = features or FEATURES
    results = []
    for feature in features:
        if persona is None:
            rating = rng.randint(1, 5)
        else:
            base = 3 + FEATURE_FIT.get(feature, {}).get(persona["behavior"], 0) + rng.gauss(0, 0.6)
            rating = max(1, min(5, int(round(base))))
        results.append({"feature": feature, "rating": rating})
    return results


def test_features_population(personas, features=None, seed=None):
    rng = random.Random(seed)
    rows = []
    for p in personas:
        for r in test_features(features, p, rng):
            rows.append({"user_id": p["user_id"], "occupation": p["occupation"], **r})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------
# Part B - product testing
# ----------------------------------------------------------------------------
def seeded_rng(seed, key):
    """
    Random generator that is fixed for a (seed, key) pair, e.g. (seed, user_id).
    Every user then reacts the same way each time, so changing only the price
    gives a fair comparison. With seed=None it is simply random.
    """
    return random.Random() if seed is None else random.Random(f"{seed}:{key}")


def make_product(name="Smartwatch", price=5000, category="Technology", tech_level="High"):
    return {"name": name, "price": int(price), "category": category, "tech_level": tech_level}


def evaluate_product(product, persona, memory=None, rng=None):
    """
    One user reacts to one product. Returns a dict with rating, would_buy, reason and the
    separate lists of positive points (pros) and concerns (cons).
    The user's remembered budget (Module 3) is used so the reaction matches what
    they said earlier.
    """
    rng = rng or random.Random()
    psy = persona["psychology"]
    budget = (memory.get_budget() if memory else None) or persona["budget_amount"]
    price = product["price"]
    ratio = price / budget

    score = 3.0
    pros, cons = [], []

    # price versus budget, scaled by price sensitivity
    sens = {"Low": 0.6, "Medium": 1.0, "High": 1.4}[psy["price_sensitivity"]]
    if ratio <= 0.5:
        score += 0.9 * sens
        pros.append("it is well within my budget")
    elif ratio <= 1.0:
        score += 0.4 * sens
        pros.append("the price fits my budget")
    elif ratio <= 1.5:
        score -= 0.8 * sens
        cons.append(f"it is above my budget of Rs.{budget:,}")
    else:
        score -= 1.8 * sens
        cons.append(f"it is far too expensive for my budget of Rs.{budget:,}")

    # category and interest
    if persona["interest"] == product["category"]:
        score += 0.8
        pros.append(f"I am interested in {product['category'].lower()}")

    # technology level versus adoption
    gap = _LEVEL[product["tech_level"]] - _LEVEL[psy["technology_adoption"]]
    if gap > 0:
        score -= 0.5 * gap
        cons.append("it looks too advanced for me")
    elif product["tech_level"] != "Low":
        score += 0.4
        pros.append("I like trying new technology")

    # risk taking matters for high-tech products
    if product["tech_level"] == "High":
        score += {"Low": -0.3, "Medium": 0.0, "High": 0.3}[psy["risk_taking"]]

    # behavior
    if persona["behavior"] == "Technology focused" and product["tech_level"] == "High":
        score += 0.4
        pros.append("the features are what I look for")
    if persona["behavior"] == "Quality focused" and product["tech_level"] != "Low" and ratio <= 1.25:
        score += 0.4
        pros.append("it looks reliable and well made")
    if persona["behavior"] == "Value focused" and ratio <= 0.8:
        score += 0.3
        pros.append("it looks like good value")
    if persona["behavior"] == "Price conscious" and ratio > 1.0:
        score -= 0.3

    # brand loyalty penalises unknown new products a little
    if psy["brand_loyalty"] == "High":
        score -= 0.3
        cons.append("I prefer brands I already trust")

    score += rng.gauss(0, 0.25)
    rating = max(1, min(5, int(round(score))))
    would_buy = rating >= 4 and ratio <= 1.25

    if would_buy:
        reason = "I would buy it because " + (" and ".join(pros[:2]) or "it suits me") + "."
    elif cons:
        reason = "I would not buy it because " + (" and ".join(cons[:2])) + "."
    else:
        reason = "I am not convinced enough to buy it."

    return {
        "user_id": persona["user_id"],
        "name": persona["name"],
        "age": persona["age"],
        "occupation": persona["occupation"],
        "budget": persona["budget"],
        "budget_amount": budget,
        "price_sensitivity": psy["price_sensitivity"],
        "interest": persona["interest"],
        "behavior": persona["behavior"],
        "rating": rating,
        "would_buy": would_buy,
        "reason": reason,
        "pros": list(pros),
        "cons": list(cons),
    }


def build_market(n=30, seed=None):
    """Create n fully-built users: persona + behavior + psychology + memory."""
    rng = random.Random(seed)
    personas, memories = [], {}
    for p in generate_population(n, seed=seed):
        p = attach_psychology(generate_behavior(p), rng)
        mem = UserMemory(p["user_id"])
        mem.remember_budget(p["budget_amount"])
        personas.append(p)
        memories[p["user_id"]] = mem
    return personas, memories


def run_simulation(product, n=30, seed=None, personas=None, memories=None):
    """Test a product on n synthetic users. Returns a DataFrame of reactions."""
    rng = random.Random(seed)
    if personas is None:
        personas, memories = build_market(n, seed)
    memories = memories or {}
    rows = [evaluate_product(product, p, memories.get(p["user_id"]), rng) for p in personas]
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------
# Part C - analysis
# ----------------------------------------------------------------------------
def purchase_intent(df):
    """Percent of users who would buy."""
    return round(100 * df["would_buy"].mean(), 1) if len(df) else 0.0


def average_rating(df):
    return round(df["rating"].mean(), 2) if len(df) else 0.0


def breakdown(df, by):
    """Purchase intent (%) and average rating for each group in column `by`."""
    g = df.groupby(by).agg(
        users=("user_id", "count"),
        avg_rating=("rating", "mean"),
        purchase_intent=("would_buy", "mean"),
    ).reset_index()
    g["avg_rating"] = g["avg_rating"].round(2)
    g["purchase_intent"] = (g["purchase_intent"] * 100).round(1)
    return g


def generate_insights(df, product):
    """Plain-language findings and recommendations."""
    out = []
    intent = purchase_intent(df)
    out.append(f"Overall purchase intent is {intent}% with an average rating of {average_rating(df)}/5.")

    occ = breakdown(df, "occupation").sort_values("purchase_intent", ascending=False)
    if len(occ) > 1:
        out.append(f"Strongest group: {occ.iloc[0]['occupation']} "
                   f"({occ.iloc[0]['purchase_intent']}% would buy). "
                   f"Weakest: {occ.iloc[-1]['occupation']} ({occ.iloc[-1]['purchase_intent']}%).")

    low = df[df["budget"] == "Low"]
    if len(low) and purchase_intent(low) < 20:
        out.append(f"Low-budget users rarely buy at Rs.{product['price']:,}. "
                   "Consider a cheaper model or a lower price.")

    high_sens = df[df["price_sensitivity"] == "High"]
    if len(high_sens) and purchase_intent(high_sens) < 25:
        out.append("Highly price-sensitive users are put off by the price. Discounts or an entry-level version may help.")

    tech = df[df["interest"] == "Technology"]
    if len(tech) and purchase_intent(tech) > intent:
        out.append("Technology-interested users respond best, so target marketing at them first.")

    if intent >= 50:
        out.append("The product looks ready for launch with the current price.")
    elif intent < 25:
        out.append("Launch risk is high at this price and positioning. Test a lower price before launching.")
    return out


def price_sweep(product, prices, n=30, seed=1):
    """Purchase intent at several price points on the SAME market, to find a good price."""
    personas, memories = build_market(n, seed)
    rows = []
    for price in prices:
        p = dict(product, price=int(price))
        df = run_simulation(p, seed=seed, personas=personas, memories=memories)
        rows.append({"price": int(price), "purchase_intent": purchase_intent(df),
                     "avg_rating": average_rating(df)})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    print("--- Module 6: Product Testing Simulation ---")
    print("Part A - feature ratings for one random user:")
    print(" ", test_features())

    product = make_product("Smartwatch", 5000, "Technology", "High")
    print(f"\nPart B - testing {product['name']} (Rs.{product['price']:,}) on 30 users")
    df = run_simulation(product, n=30, seed=42)
    print(df[["user_id", "occupation", "budget", "rating", "would_buy"]].head(8).to_string(index=False))

    print("\nPart C - analysis")
    print("  Purchase intent:", purchase_intent(df), "%")
    print("  Average rating :", average_rating(df))
    print("\nBy occupation:\n", breakdown(df, "occupation").to_string(index=False))
    print("\nInsights:")
    for line in generate_insights(df, product):
        print(" -", line)
    print("\nPrice sweep:\n", price_sweep(product, [2000, 3000, 4000, 5000, 7000]).to_string(index=False))
