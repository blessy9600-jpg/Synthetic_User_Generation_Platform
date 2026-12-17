"""
Module 5 - Synthetic Interview and Survey Engine
================================================
Asks a synthetic user a question and returns a rule-based answer that depends on
their behavior (first prototype: rule-based, no AI model needed).

Extras beyond the basic notebook version:
  * recognises question types: expectation, budget, purchase, features,
    brand, improvement
  * answers use the persona's psychology (price sensitivity, brand loyalty ...)
  * uses Module 3 memory, so the answer to "Would you buy a Rs.5,000 product?"
    stays consistent with the budget stated earlier
  * run_interview() for one user and run_survey() for many users

Run it on its own:   python modules/module5_interview.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.module1_persona import generate_population  # noqa: E402
from modules.module2_behavior import generate_behavior  # noqa: E402
from modules.module3_memory import UserMemory, extract_amount  # noqa: E402
from modules.module4_psychology import attach_psychology  # noqa: E402

DEFAULT_QUESTIONS = [
    "What do you expect from this product?",
    "What is your shopping budget?",
    "Would you purchase a Rs.5,000 product?",
    "Which features matter most to you?",
    "How do you feel about trying a new brand?",
    "What improvements would you suggest?",
]

EXPECTATION = {
    "Price conscious": "I would prefer affordable pricing and attractive discounts.",
    "Technology focused": "I would prefer advanced features and a smooth digital experience.",
    "Value focused": "I would expect good quality that justifies the price I pay.",
    "Convenience focused": "I would prefer a simple and convenient application.",
    "Quality focused": "I would prefer reliable and high-quality products.",
}

FEATURES = {
    "Price conscious": "Discounts, easy price comparison and cash on delivery.",
    "Technology focused": "AI recommendations, fast performance and regular updates.",
    "Value focused": "Durability, warranty and honest reviews.",
    "Convenience focused": "Free and fast delivery, and one-tap reordering.",
    "Quality focused": "Build quality, reliability and a good warranty.",
}

IMPROVEMENT = {
    "Price conscious": "Offer a cheaper plan and more frequent sales.",
    "Technology focused": "Add smarter personalisation and a faster app.",
    "Value focused": "Show clear proof of quality, with reviews and warranty details.",
    "Convenience focused": "Make checkout shorter and delivery quicker.",
    "Quality focused": "Improve reliability and publish independent quality reviews.",
}


def classify_question(question):
    q = question.lower()
    if "budget" in q:
        return "budget"
    if any(w in q for w in ("purchase", "buy", "afford")):
        return "purchase"
    if "feature" in q:
        return "features"
    if "brand" in q:
        return "brand"
    if "improve" in q or "suggest" in q:
        return "improvement"
    return "expectation"


def generate_answer(question, persona, memory=None):
    """
    Answer a question as the persona. If a UserMemory is given, the answer is
    consistent with earlier answers.
    """
    kind = classify_question(question)
    behavior = persona.get("behavior", "Convenience focused")
    psy = persona.get("psychology", {})

    if kind == "budget":
        amount = persona["budget_amount"]
        if memory is not None and memory.get_budget() is not None:
            amount = memory.get_budget()
        return f"My budget is Rs.{amount:,}."

    if kind == "purchase":
        price = extract_amount(question.replace("Rs.", "").replace("₹", ""))
        if price is None:
            return "It depends on the price and what I get for it."
        budget = memory.get_budget() if memory else persona["budget_amount"]
        if budget is None:
            budget = persona["budget_amount"]
        if memory is not None and memory.get_budget() is not None:
            decision, why = memory.check_purchase_consistency(price)
        else:
            decision = "yes" if price <= budget else ("stretch" if price <= budget * 1.25 else "no")
            why = ""
        if decision == "yes":
            return f"Yes, Rs.{price:,} fits within my budget of Rs.{budget:,}."
        if decision == "stretch":
            extra = " I would wait for a discount." if psy.get("price_sensitivity") == "High" else ""
            return f"It is a bit above my budget of Rs.{budget:,}; I might stretch for it.{extra}"
        return f"No. As I said, my budget is Rs.{budget:,}, so Rs.{price:,} is too much for me."

    if kind == "features":
        return FEATURES.get(behavior, FEATURES["Convenience focused"])

    if kind == "brand":
        loyalty = psy.get("brand_loyalty", "Medium")
        return {
            "High": "I stick to brands I trust and rarely switch.",
            "Medium": "I would try a new brand if it has good reviews.",
            "Low": "I switch brands easily if I find a better offer.",
        }[loyalty]

    if kind == "improvement":
        return IMPROVEMENT.get(behavior, IMPROVEMENT["Convenience focused"])

    return EXPECTATION.get(behavior, EXPECTATION["Convenience focused"])


def run_interview(persona, questions=None, memory=None):
    """Interview one user. Answers are saved to memory. Returns a list of Q&A dicts."""
    questions = questions or DEFAULT_QUESTIONS
    memory = memory if memory is not None else UserMemory(persona.get("user_id"))
    if memory.get_budget() is None:
        memory.remember_budget(persona["budget_amount"])
    transcript = []
    for q in questions:
        a = generate_answer(q, persona, memory)
        memory.add_memory(q, a, topic=classify_question(q))
        transcript.append({"question": q, "answer": a})
    return transcript


def run_survey(personas, question):
    """Ask the same question to many users. Returns a list of dict rows."""
    rows = []
    for p in personas:
        rows.append({
            "user_id": p["user_id"],
            "occupation": p["occupation"],
            "behavior": p["behavior"],
            "answer": generate_answer(question, p),
        })
    return rows


if __name__ == "__main__":
    print("--- Module 5: Synthetic Interview and Survey Engine ---")
    rng = random.Random(11)
    user = generate_population(1, seed=11)[0]
    user = attach_psychology(generate_behavior(user), rng)
    print(f"Interviewing {user['name']} ({user['occupation']}, {user['behavior']})\n")
    for turn in run_interview(user):
        print("Q:", turn["question"])
        print("A:", turn["answer"], "\n")

    print("Survey: 'What do you expect from this product?' on 5 users")
    people = [attach_psychology(generate_behavior(p), rng) for p in generate_population(5, seed=5)]
    for row in run_survey(people, "What do you expect from this product?"):
        print(f"  {row['occupation']:<18} | {row['answer']}")
