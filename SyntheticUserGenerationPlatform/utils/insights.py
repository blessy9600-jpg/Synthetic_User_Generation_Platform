"""Extra features built on the existing engine and modules (no Streamlit): launch readiness, SWOT, action plan,
price optimiser, what-if comparison and 'ask the personas'."""
from __future__ import annotations

from modules import module5_interview as m5
from services import demo_engine as de


def product_data(a: dict) -> dict:
    """A saved analysis row -> the input dict the engine expects."""
    return {"name": a["product_name"], "category": a["category"], "description": a["description"],
            "target_audience": a["target_audience"], "price": float(a["price"]), "features": a["features"],
            "usp": a["usp"], "competitors": a["competitors"]}


def _items(text: str) -> list:
    return [x for x in de._split_items(text or "")]


# ---------------------------------------------------------------- launch readiness
def readiness(a: dict) -> dict:
    """A 0-100 launch readiness score from six checks. It is a simulated indicator, not a guarantee."""
    r = a["result"]
    sim = de.simulate(product_data(a))
    ev = de.evidence(sim)
    s = r["sentiment"]
    checks = []

    def add(name, points, maximum, detail):
        checks.append({"name": name, "points": round(points, 1), "max": maximum, "detail": detail,
                       "status": "pass" if points >= 0.8 * maximum else "partial" if points >= 0.4 * maximum else "fail"})

    have = [bool(a["product_name"]), len(a["description"]) >= 60, len(a["target_audience"]) >= 10,
            len(_items(a["features"])) >= 3, bool(a["usp"]), bool(a["competitors"])]
    labels = ["name", "description of 60+ characters", "target audience", "3 or more features", "unique selling point",
              "competitors"]
    missing = [l for l, ok in zip(labels, have) if not ok]
    add("Product information is complete", 20 * sum(have) / len(have), 20,
        "All details given." if not missing else "Missing: " + ", ".join(missing) + ".")
    score = r["purchase_interest"]["score"]
    add("Purchase interest", 25 * score / 100, 25, f"Simulated purchase interest is {score} / 100.")
    add("Positive sentiment", 20 * min(s["positive"] / 50, 1), 20, f"{s['positive']}% of simulated customers are positive (50% or more is full marks).")
    neg_pts = 15 if s["negative"] <= 20 else 0 if s["negative"] >= 55 else 15 * (55 - s["negative"]) / 35
    add("Low negative sentiment", neg_pts, 15, f"{s['negative']}% negative (20% or less is full marks, 55% or more is zero).")
    best = max(c["intent"] for c in sim["curve"]) or 1
    now = next((c["intent"] for c in sim["curve"] if c["price"] == sim["product"]["price"]), best)
    add("Price is well chosen", 10 * min(now / best, 1), 10,
        f"At your price {now:.0f}% would buy; the best price tested reaches {best:.0f}%.")
    add("Target audience match", 10 * sim["matched"] / sim["n"], 10, sim["audience_note"])
    total = round(sum(c["points"] for c in checks))
    verdict = "Ready to launch" if total >= 75 else "Almost ready" if total >= 50 else "Not ready yet"
    final = r["recommendation"]["verdict"]  # readiness can never look better than the final recommendation
    if final == "High Risk":
        verdict = "Not ready yet"
    elif final == "Needs Improvement" and verdict == "Ready to launch":
        verdict = "Almost ready"
    return {"score": total, "verdict": verdict, "checks": checks, "evidence": ev}


def swot(a: dict) -> dict:
    r, sim = a["result"], de.simulate(product_data(a))
    ev = de.evidence(sim)
    best = max(ev["segments"]["occupation"], key=lambda x: x["intent"], default=None)
    opp = [r["market_opportunity"]["assessment"]]
    if best:
        opp.append(f"{best['label']} respond best ({best['intent']:.0f}% would buy), so start marketing there.")
    opp += [f"{m['pct']:.0f}% of simulated customers like: {m['text']}." for m in ev["motivations"][:2]]
    threats = [f"{o['pct']:.0f}% of simulated customers worry about: {o['text']}." for o in ev["objections"][:3]]
    if a["competitors"]:
        threats.append(f"Competes with {a['competitors']}.")
    return {"Strengths": r["strengths"][:5], "Weaknesses": r["problems"][:5], "Opportunities": opp[:5],
            "Threats": threats[:5] or ["No strong objections appeared in the simulation."]}


def action_plan(a: dict) -> list:
    imps = list(a["result"]["improvements"])
    plan = [("This week", imps[:2]), ("This month", imps[2:4]), ("Before launch", imps[4:])]
    plan[-1][1].append("Test the idea with at least 30 real customers (a short survey or a pilot). "
                       "This report is a simulation and cannot replace that.")
    return [(when, items) for when, items in plan if items]


# ---------------------------------------------------------------- price optimiser
def price_grid(price: float, low: float = 0.4, high: float = 2.0, steps: int = 13) -> list:
    return [max(1, round(price * (low + (high - low) * i / (steps - 1)))) for i in range(steps)]


def optimise_price(a: dict, prices: list | None = None) -> dict:
    sim = de.simulate(product_data(a))
    rows = de.price_test(sim, prices or price_grid(float(a["price"])))
    best_rev = max(rows, key=lambda r: (r["revenue_index"], -r["price"]))
    best_intent = max(rows, key=lambda r: (r["intent"], -r["price"]))
    now = next((r for r in de.price_test(sim, [a["price"]])), None)
    return {"rows": rows, "best_revenue": best_rev, "best_intent": best_intent, "current": now}


# ---------------------------------------------------------------- what-if
def what_if(a: dict, changes: dict) -> dict:
    """Re-run the demo engine for the saved product and for a changed copy, and report the differences."""
    base_data = product_data(a)
    new_data = dict(base_data, **{k: v for k, v in changes.items() if v is not None})
    base, _ = de.analyse(base_data)
    new, _ = de.analyse(new_data)

    def pick(res):
        return {"score": res["purchase_interest"]["score"], "level": res["purchase_interest"]["level"],
                "positive": res["sentiment"]["positive"], "neutral": res["sentiment"]["neutral"],
                "negative": res["sentiment"]["negative"], "verdict": res["recommendation"]["verdict"]}
    b, n = pick(base), pick(new)
    return {"base": b, "new": n, "new_data": new_data, "new_result": new,
            "delta": {"score": n["score"] - b["score"], "positive": n["positive"] - b["positive"],
                      "negative": n["negative"] - b["negative"]}}


# ---------------------------------------------------------------- ask the personas
def ask_personas(a: dict, question: str) -> list:
    sim = de.simulate(product_data(a))
    out = []
    for r in de.pick_personas(sim):
        user = sim["by_id"][r["user_id"]]
        out.append({"name": de._first(user["name"]), "occupation": user["occupation"], "behavior": user["behavior"],
                    "would_buy": r["would_buy"], "answer": m5.generate_answer(question, user)})
    return out
