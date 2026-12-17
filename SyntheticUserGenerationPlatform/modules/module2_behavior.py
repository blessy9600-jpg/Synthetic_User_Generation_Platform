"""
Module 2 - Behavior Engine
==========================
Decides the shopping behavior of a persona from their profile.

  Student            -> Price conscious
  Software Engineer  -> Technology focused
  Business Owner     -> Value focused
  Doctor             -> Quality focused (reliability and trust matter most)
  everyone else      -> Convenience focused

Extras beyond the basic notebook version:
  * more occupations (Doctor, Freelancer)
  * shopping channel, decision style and delivery preference
  * age-based adjustment (younger users research more, older users want simplicity)
  * a short human-readable behavior description

Run it on its own:   python modules/module2_behavior.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.module1_persona import generate_persona, generate_population  # noqa: E402

BEHAVIOR_BY_OCCUPATION = {
    "Student": "Price conscious",
    "Software Engineer": "Technology focused",
    "Business Owner": "Value focused",
    "Freelancer": "Value focused",
    "Teacher": "Convenience focused",
    "Homemaker": "Convenience focused",
    "Doctor": "Quality focused",
}

BEHAVIOR_DESCRIPTION = {
    "Price conscious": "Compares prices and waits for discounts before buying.",
    "Technology focused": "Cares about features, specs and a smooth digital experience.",
    "Value focused": "Wants the best return for the money and judges quality against price.",
    "Convenience focused": "Prefers fast delivery and a simple, hassle-free experience.",
    "Quality focused": "Prefers reliable, well-reviewed, high-quality products from trusted brands.",
}

SHOPPING_CHANNEL = {
    "Price conscious": "Comparison sites and sale events",
    "Technology focused": "Brand websites and tech reviews",
    "Value focused": "Marketplaces with ratings and reviews",
    "Convenience focused": "Mobile app with quick delivery",
    "Quality focused": "Trusted brands with verified reviews",
}


def generate_behavior(persona):
    """Return a copy of the persona with behavior fields added."""
    persona = dict(persona)
    behavior = BEHAVIOR_BY_OCCUPATION.get(persona["occupation"], "Convenience focused")

    persona["behavior"] = behavior
    persona["behavior_description"] = BEHAVIOR_DESCRIPTION[behavior]
    persona["shopping_channel"] = SHOPPING_CHANNEL[behavior]
    persona["decision_style"] = "Researches a lot" if persona["age"] < 30 else (
        "Balanced" if persona["age"] < 45 else "Prefers simple, trusted choices")
    persona["delivery_preference"] = (
        "Fast delivery" if behavior == "Convenience focused" else "Standard delivery is fine")
    return persona


if __name__ == "__main__":
    print("--- Module 2: Behavior Engine ---")
    user = generate_behavior(generate_persona())
    for key, value in user.items():
        print(f"  {key:<22}: {value}")
    print("\nBehavior of 5 users:")
    for p in generate_population(5, seed=7):
        p = generate_behavior(p)
        print(f"  {p['occupation']:<18} -> {p['behavior']}")
