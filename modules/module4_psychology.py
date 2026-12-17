"""
Module 4 - Psychology Engine
============================
Gives each synthetic user psychological traits: risk taking, price sensitivity,
brand loyalty and technology adoption (each Low / Medium / High).

NOTE: these are fictional simulation parameters, not psychological diagnoses or
scientifically validated personality measurements.

Extras beyond the basic notebook version:
  * pure random mode (like the notebook) or persona-aware mode, where traits
    are nudged by the persona (students are more price sensitive, software
    engineers adopt technology faster, high budget lowers price sensitivity)
  * numeric trait scores (1-3) and a short summary line
  * reproducible with a seed

Run it on its own:   python modules/module4_psychology.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.module1_persona import generate_persona  # noqa: E402

LEVELS = ["Low", "Medium", "High"]
TRAITS = ["risk_taking", "price_sensitivity", "brand_loyalty", "technology_adoption"]
SCORE = {"Low": 1, "Medium": 2, "High": 3}


def generate_psychology(persona=None, rng=None):
    """
    Return a dict of the four traits.
    With no persona, every trait is uniformly random (the basic version).
    With a persona, the weights shift to match the profile.
    """
    rng = rng or random.Random()
    weights = {t: [1, 1, 1] for t in TRAITS}  # [Low, Medium, High]

    if persona:
        if persona["occupation"] == "Student":
            weights["price_sensitivity"] = [1, 3, 6]
            weights["risk_taking"] = [2, 3, 3]
        if persona["occupation"] == "Software Engineer":
            weights["technology_adoption"] = [1, 3, 6]
        if persona["occupation"] == "Business Owner":
            weights["risk_taking"] = [1, 3, 5]
        if persona["occupation"] in ("Teacher", "Homemaker"):
            weights["brand_loyalty"] = [1, 3, 4]
        if persona.get("budget") == "High":
            weights["price_sensitivity"] = [6, 3, 1]
        elif persona.get("budget") == "Low":
            weights["price_sensitivity"] = [1, 3, 6]
        if persona.get("interest") == "Technology":
            weights["technology_adoption"] = [1, 3, 6]
        if persona.get("age", 30) > 45:
            weights["technology_adoption"] = [5, 3, 1]

    return {t: rng.choices(LEVELS, weights=weights[t])[0] for t in TRAITS}


def attach_psychology(persona, rng=None):
    """Return a copy of the persona with a 'psychology' dict and a summary line."""
    persona = dict(persona)
    psy = generate_psychology(persona, rng)
    persona["psychology"] = psy
    persona["psychology_summary"] = describe_psychology(psy)
    return persona


def describe_psychology(psy):
    parts = []
    parts.append({"Low": "plays it safe", "Medium": "takes moderate risks",
                  "High": "likes taking risks"}[psy["risk_taking"]])
    parts.append({"Low": "not very price sensitive", "Medium": "watches prices a little",
                  "High": "very price sensitive"}[psy["price_sensitivity"]])
    parts.append({"Low": "switches brands easily", "Medium": "somewhat brand loyal",
                  "High": "strongly brand loyal"}[psy["brand_loyalty"]])
    parts.append({"Low": "slow to adopt new tech", "Medium": "adopts tech at a normal pace",
                  "High": "an early tech adopter"}[psy["technology_adoption"]])
    return "; ".join(parts).capitalize() + "."


def psychology_scores(psy):
    """Numeric version (1-3) of the traits, useful for calculations."""
    return {k: SCORE[v] for k, v in psy.items()}


if __name__ == "__main__":
    print("--- Module 4: Psychology Engine ---")
    print("Random profile (basic mode):")
    print(" ", generate_psychology())
    persona = generate_persona(random.Random(3))
    persona = attach_psychology(persona, random.Random(3))
    print(f"\nPersona-aware profile for a {persona['occupation']} ({persona['budget']} budget):")
    print(" ", persona["psychology"])
    print(" ", persona["psychology_summary"])
