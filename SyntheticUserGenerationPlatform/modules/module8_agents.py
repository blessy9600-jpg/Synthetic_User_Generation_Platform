"""
Module 8 - Multi-Agent User Interaction Framework
=================================================
Instead of asking one system to do everything, we create several specialised
agents. Each does one job, and an orchestrator coordinates them and combines
their results.

    Persona Agent          creates synthetic users
    Interview Agent        conducts interviews
    Product Testing Agent  evaluates product features
    Journey Agent          simulates customer journeys
    Analytics Agent        analyses feedback
    Orchestrator           coordinates the agents and combines their results

At this stage these are specialised Python functions, not yet autonomous AI agents.
Later they can be upgraded with LLM reasoning, tools and task-specific instructions.

The five basic agents and main_orchestrator() work like the notebook.
Extras beyond the basic notebook version:
  * AgentLog: a trace showing which agent did what, in order, and how long it took
  * product-aware pipeline (reaction to a product + journey outcome)
  * interview_full_agent(): a full multi-question interview with memory
  * analytics_agent(): purchase intent, rating, breakdowns and insights for many users
  * population_orchestrator(): runs every agent for n users
  * build_report(): a plain-text summary the company can read or download

Run it on its own:   python modules/module8_agents.py
"""
import os
import random
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.module1_persona import generate_persona  # noqa: E402
from modules.module2_behavior import generate_behavior  # noqa: E402
from modules.module3_memory import UserMemory  # noqa: E402
from modules.module4_psychology import attach_psychology  # noqa: E402
from modules.module5_interview import generate_answer, run_interview  # noqa: E402
from modules.module6_product_testing import (  # noqa: E402
    evaluate_product, seeded_rng, test_features, purchase_intent, average_rating,
    breakdown, generate_insights)
from modules.module7_journey import (  # noqa: E402
    simulate_journey, simulate_journey_with_outcome, journey_funnel, most_common_drop_step)


class AgentLog:
    """Records which agent ran, what it did and how long it took."""

    def __init__(self):
        self.events = []

    def add(self, agent, task, started=None):
        self.events.append({
            "step": len(self.events) + 1,
            "agent": agent,
            "task": task,
            "ms": round((time.perf_counter() - started) * 1000, 2) if started else 0.0,
        })


# ------------------------------------------------------------------ the five agents
def persona_agent(rng=None, log=None):
    """Persona Agent: creates a synthetic user."""
    t = time.perf_counter()
    user = generate_persona(rng)
    if log:
        log.add("Persona Agent", f"Created {user['name']} ({user['occupation']})", t)
    return user


def interview_agent(user, question="What do you expect?", log=None):
    """Interview Agent: gives the user a behavior and asks one question."""
    t = time.perf_counter()
    user = generate_behavior(user) if "behavior" not in user else user
    if "psychology" not in user:
        user = attach_psychology(user)
    answer = generate_answer(question, user)
    if log:
        log.add("Interview Agent", f"Asked: {question}", t)
    return answer


def product_testing_agent(user=None, rng=None, log=None):
    """Product Testing Agent: rates the features (based on the user if one is given)."""
    t = time.perf_counter()
    result = test_features(persona=user, rng=rng)
    if log:
        log.add("Product Testing Agent", f"Rated {len(result)} features", t)
    return result


def journey_agent(user, log=None):
    """Journey Agent: simulates the customer journey."""
    t = time.perf_counter()
    result = simulate_journey(user)
    if log:
        log.add("Journey Agent", f"Planned {len(result)} steps", t)
    return result


def analytics_agent(reactions, product, outcomes=None, log=None):
    """Analytics Agent: analyses the feedback of many users (DataFrame from Module 6)."""
    t = time.perf_counter()
    out = {
        "purchase_intent": purchase_intent(reactions),
        "average_rating": average_rating(reactions),
        "by_occupation": breakdown(reactions, "occupation"),
        "by_budget": breakdown(reactions, "budget"),
        "by_price_sensitivity": breakdown(reactions, "price_sensitivity"),
        "insights": generate_insights(reactions, product),
    }
    if outcomes:
        out["funnel"] = journey_funnel(outcomes)
        out["drop_step"] = most_common_drop_step(outcomes)
    if log:
        log.add("Analytics Agent", f"Analysed {len(reactions)} users", t)
    return out


# ------------------------------------------------------------------ extra agents
def interview_full_agent(user, questions=None, log=None):
    """Full interview with memory (Modules 3 and 5)."""
    t = time.perf_counter()
    user = generate_behavior(user) if "behavior" not in user else user
    if "psychology" not in user:
        user = attach_psychology(user)
    transcript = run_interview(user, questions, UserMemory(user.get("user_id")))
    if log:
        log.add("Interview Agent", f"Full interview, {len(transcript)} questions", t)
    return transcript


def product_reaction_agent(user, product, rng=None, log=None):
    """Product Testing Agent (extended): the user's reaction to a whole product."""
    t = time.perf_counter()
    reaction = evaluate_product(product, user, rng=rng)
    if log:
        log.add("Product Testing Agent", f"Reaction to {product['name']}: rating {reaction['rating']}", t)
    return reaction


def journey_outcome_agent(user, product, rng=None, log=None, reaction=None):
    """Journey Agent (extended): walk the journey and find where the user drops off."""
    t = time.perf_counter()
    outcome = simulate_journey_with_outcome(user, product, rng, reaction=reaction)
    if log:
        last = outcome[-1]
        log.add("Journey Agent", f"Ended at {last['step']} ({'completed' if last['passed'] else 'dropped'})", t)
    return outcome


# ------------------------------------------------------------------ orchestrators
def main_orchestrator(product=None, seed=None):
    """
    Runs the agents for ONE user and combines the results.
    Without a product it returns exactly what the notebook returns
    (persona, interview, testing, journey), plus the agent log.
    With a product it also returns the user's reaction and journey outcome.
    """
    rng = random.Random(seed)
    log = AgentLog()

    user = persona_agent(rng, log)
    user = attach_psychology(generate_behavior(user), rng)
    interview = interview_agent(user, log=log)
    testing = product_testing_agent(user, rng, log)
    journey = journey_agent(user, log)

    result = {"persona": user, "interview": interview, "testing": testing, "journey": journey}
    if product:
        reaction = product_reaction_agent(user, product, rng, log)
        result["product_reaction"] = reaction
        result["journey_outcome"] = journey_outcome_agent(user, product, rng, log, reaction)
    result["log"] = log.events
    return result


def population_orchestrator(product, n=30, seed=None):
    """Runs all the agents for n users, then the Analytics Agent over everyone."""
    rng = random.Random(seed)
    log = AgentLog()
    t = time.perf_counter()
    users = []
    for i in range(n):
        u = generate_persona(rng, user_id=f"U{i + 1:03d}")
        users.append(attach_psychology(generate_behavior(u), rng))
    log.add("Persona Agent", f"Created {n} users", t)

    t = time.perf_counter()
    reactions = [evaluate_product(product, u, rng=seeded_rng(seed, u["user_id"])) for u in users]
    log.add("Product Testing Agent", f"Collected {n} reactions", t)

    t = time.perf_counter()
    outcomes = [simulate_journey_with_outcome(u, product, seeded_rng(seed, u["user_id"] + "-journey"), reaction=r)
                for u, r in zip(users, reactions)]
    log.add("Journey Agent", f"Simulated {n} journeys", t)

    df = pd.DataFrame(reactions)
    analytics = analytics_agent(df, product, outcomes, log)
    return {"users": users, "reactions": df, "outcomes": outcomes,
            "analytics": analytics, "log": log.events}


def build_report(product, population_result):
    """Plain-text summary for the company."""
    a = population_result["analytics"]
    n = len(population_result["reactions"])
    lines = [
        f"PRODUCT TEST REPORT: {product['name']}",
        f"Price: Rs.{product['price']:,} | Category: {product['category']} | Technology: {product['tech_level']}",
        f"Virtual customers tested: {n}",
        "",
        f"Purchase intent : {a['purchase_intent']}%",
        f"Average rating  : {a['average_rating']} / 5",
    ]
    if a.get("drop_step"):
        lines.append(f"Most users leave the journey at: {a['drop_step']}")
    lines += ["", "Key insights:"] + [f"- {x}" for x in a["insights"]]
    lines += ["", "Note: customers are simulated, so results show trends and do not replace real research."]
    return "\n".join(lines)


if __name__ == "__main__":
    from modules.module6_product_testing import make_product

    print("--- Module 8: Multi-Agent User Interaction Framework ---")
    product = make_product("Smartwatch", 5000, "Technology", "High")

    print("Basic orchestrator (like the notebook):")
    basic = main_orchestrator(seed=8)
    for key in ("persona", "interview", "testing", "journey"):
        print(f"  {key}: {basic[key]}")

    print("\nOrchestrator with a product:")
    full = main_orchestrator(product, seed=8)
    print("  reaction:", full["product_reaction"]["rating"], "-", full["product_reaction"]["reason"])
    print("  journey outcome:", [(s["step"], s["passed"]) for s in full["journey_outcome"]])
    print("\nAgent log:")
    for e in full["log"]:
        print(f"  {e['step']}. {e['agent']:<22} {e['task']}  ({e['ms']} ms)")

    print("\nPopulation run (30 users):")
    pop = population_orchestrator(product, 30, seed=8)
    print(build_report(product, pop))
