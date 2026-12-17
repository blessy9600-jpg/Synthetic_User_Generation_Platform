"""
Module 7 - Customer Journey Simulation
======================================
Simulates the steps a synthetic user follows while shopping.

Basic journey (same as the notebook):
    Open Application -> Search Product -> Compare Prices -> Add to Cart
    -> Checkout -> Payment
    A low-budget user gets an extra step, "Check Discounts", at position 2.

Extras beyond the basic notebook version:
  * the journey depends on behavior and psychology too (quality focused users check
    product reviews, technology focused users read specifications, convenience focused users choose fast delivery,
    price sensitive users apply coupons, brand loyal users visit the brand page)
  * simulate_journey_with_outcome(): the user can DROP OFF at a step, with a reason,
    depending on how they react to a product (uses Module 6)
  * journey_funnel(): how many users reach each step, and drop-off percentage
  * most_common_drop_step() to show where the company loses customers

Run it on its own:   python modules/module7_journey.py
"""
import os
import random
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.module1_persona import generate_population  # noqa: E402
from modules.module2_behavior import generate_behavior  # noqa: E402
from modules.module4_psychology import attach_psychology  # noqa: E402
from modules.module6_product_testing import make_product, evaluate_product  # noqa: E402

BASE_JOURNEY = [
    "Open Application",
    "Search Product",
    "Compare Prices",
    "Add to Cart",
    "Checkout",
    "Payment",
]


def simulate_journey(persona, extended=True):
    """
    Return the list of steps this user follows.
    extended=False gives exactly the notebook version (only the budget rule).
    """
    journey = list(BASE_JOURNEY)

    if persona["budget"] == "Low":
        journey.insert(2, "Check Discounts")

    if not extended:
        return journey

    behavior = persona.get("behavior")
    psy = persona.get("psychology", {})

    if behavior == "Technology focused":
        journey.insert(journey.index("Compare Prices"), "Read Specifications")
    if behavior == "Quality focused":
        journey.insert(journey.index("Compare Prices"), "Check Product Reviews")
    if behavior == "Value focused":
        journey.insert(journey.index("Add to Cart"), "Read Reviews")
    if behavior == "Convenience focused":
        journey.insert(journey.index("Checkout"), "Choose Fast Delivery")
    if psy.get("price_sensitivity") == "High" and "Check Discounts" not in journey:
        journey.insert(journey.index("Compare Prices"), "Check Discounts")
    if psy.get("price_sensitivity") == "High":
        journey.insert(journey.index("Payment"), "Apply Coupon")
    if psy.get("brand_loyalty") == "High":
        journey.insert(journey.index("Search Product") + 1, "Visit Brand Page")
    return journey


def simulate_journey_with_outcome(persona, product=None, rng=None, reaction=None):
    """
    Walk the journey step by step for a product. Pass an existing `reaction` (Module 6) so
    the journey stays consistent with the rating and buy decision already recorded.
    Returns a list of dicts:
    {"step", "passed", "reason"}. The walk stops at the first step where the user drops off.
    """
    rng = rng or random.Random()
    product = product or make_product()
    steps = simulate_journey(persona)
    if reaction is None:
        reaction = evaluate_product(product, persona, rng=rng)
    ratio = product["price"] / max(reaction["budget_amount"], 1)
    sens = persona["psychology"]["price_sensitivity"]

    def decide(step):
        if step == "Search Product":
            ok = persona["interest"] == product["category"] or rng.random() < 0.9
            return ok, "Found the product." if ok else "Did not find a product that matched the search."
        if step == "Compare Prices":
            ok = not (ratio > 1.5 and sens == "High")
            return ok, "Price looks acceptable." if ok else "Found cheaper alternatives and left."
        if step == "Add to Cart":
            ok = reaction["rating"] >= 3
            return ok, "Liked the product and added it to the cart." if ok else \
                "Was not convinced enough to add it to the cart."
        if step == "Checkout":
            ok = ratio <= 1.5 and reaction["rating"] >= 3
            return ok, "Went to checkout." if ok else "Left the cart because the total was too high."
        if step == "Payment":
            ok = reaction["would_buy"]
            return ok, "Completed the payment." if ok else reaction["reason"]
        return True, "Continued."

    outcome = []
    for step in steps:
        ok, why = decide(step)
        outcome.append({"step": step, "passed": bool(ok), "reason": why})
        if not ok:
            break
    return outcome


def journey_funnel(outcomes):
    """
    outcomes: list of results from simulate_journey_with_outcome.
    Returns a DataFrame: step, users reached, users who passed it, drop-off %.
    """
    reached = {s: 0 for s in BASE_JOURNEY}
    passed = {s: 0 for s in BASE_JOURNEY}
    for out in outcomes:
        for item in out:
            if item["step"] in reached:
                reached[item["step"]] += 1
                if item["passed"]:
                    passed[item["step"]] += 1
    rows = []
    for s in BASE_JOURNEY:
        r, p = reached[s], passed[s]
        rows.append({"step": s, "reached": r, "passed": p,
                     "drop_off_pct": round(100 * (r - p) / r, 1) if r else 0.0})
    return pd.DataFrame(rows)


def most_common_drop_step(outcomes):
    """The step where most users leave, or None if nobody dropped."""
    drops = {}
    for out in outcomes:
        last = out[-1]
        if not last["passed"]:
            drops[last["step"]] = drops.get(last["step"], 0) + 1
    return max(drops, key=drops.get) if drops else None


if __name__ == "__main__":
    print("--- Module 7: Customer Journey Simulation ---")
    rng = random.Random(4)
    people = [attach_psychology(generate_behavior(p), rng) for p in generate_population(30, seed=4)]

    print("Basic journey (notebook version) of the first user "
          f"({people[0]['occupation']}, {people[0]['budget']} budget):")
    print(" ", simulate_journey(people[0], extended=False))
    print("Extended journey:")
    print(" ", simulate_journey(people[0]))

    product = make_product("Smartwatch", 5000, "Technology", "High")
    outcomes = [simulate_journey_with_outcome(p, product, rng) for p in people]
    print("\nFirst user's walk through the journey:")
    for s in outcomes[0]:
        print(f"  {s['step']:<18} {'PASS' if s['passed'] else 'DROP'}  {s['reason']}")
    print("\nFunnel for 30 users:")
    print(journey_funnel(outcomes).to_string(index=False))
    print("\nMost users leave at:", most_common_drop_step(outcomes))
