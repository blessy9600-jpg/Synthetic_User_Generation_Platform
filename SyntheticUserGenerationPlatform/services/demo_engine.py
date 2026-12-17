"""
Demo engine
===========
Produces a complete analysis WITHOUT any AI service, by running the Synthetic User Platform:

    Module 1  generate_persona     virtual customers (age, occupation, budget, city)
    Module 2  generate_behavior    shopping style
    Module 4  attach_psychology    price sensitivity, brand loyalty, technology adoption, risk taking
    Module 3  UserMemory           each persona remembers their budget
    Module 5  run_interview        what a persona says in their own words
    Module 6  evaluate_product     rating, buy decision, reasons for every customer
    Module 7  simulate_journey     where customers drop off while shopping
    Module 8  analytics_agent      purchase intent, breakdowns and insights

The same engine also supplies the "simulation evidence" shown beside Gemini's analysis, so the
numbers in a report are always grounded in an inspectable simulation.

Everything is deterministic: the same product details always give the same result.
"""
from __future__ import annotations

import hashlib
import random
import re
from functools import lru_cache

import pandas as pd

from modules import module1_persona as m1
from modules import module2_behavior as m2
from modules import module3_memory as m3
from modules import module4_psychology as m4
from modules import module5_interview as m5
from modules import module6_product_testing as m6
from modules import module7_journey as m7
from modules import module8_agents as m8
from services import scoring

SIM_USERS = 150
LOW_BUDGET_NOTE_PRICE = 30_000  # above this, the module budgets (Rs.500-30,000) make most customers say no

DISCLAIMER = ("This analysis is AI-generated and simulated. The customers shown are fictional personas, not "
              "surveyed people, and the figures are not statistically validated market research. "
              "Confirm important decisions with real customers.")

# Platform category -> category understood by Module 6
CATEGORY_MAP = {
    "Electronics & Gadgets": "Technology",
    "Software & Apps": "Technology",
    "Health & Wellness": "Healthcare",
    "Education & Learning": "Education",
    "Finance & Fintech": "Finance",
    "Fashion & Lifestyle": "Shopping",
    "Food & Beverage": "Shopping",
    "Home & Living": "Shopping",
    "Travel & Mobility": "Shopping",
    "Other": "Shopping",
}
BASE_TECH = {"Electronics & Gadgets": 1, "Software & Apps": 2, "Finance & Fintech": 1}
TECH_WORDS = ("ai", "smart", "iot", "bluetooth", "sensor", "gps", "app", "wireless", "automatic", "automated",
              "machine learning", "blockchain", "5g", "cloud", "digital", "connected", "wifi", "wi-fi",
              "algorithm", "biometric", "tracking")

AUDIENCE_RULES = [
    (("student", "college", "university", "school", "teen", "youth", "young"), {"Student"}),
    (("professional", "working", "employee", "office", "corporate", "executive", "salaried"),
     {"Software Engineer", "Doctor", "Freelancer", "Business Owner", "Teacher"}),
    (("engineer", "developer", "programmer", "techie", "software"), {"Software Engineer"}),
    (("entrepreneur", "business", "shop owner", "founder", "startup", "merchant"), {"Business Owner"}),
    (("parent", "mother", "mom", "homemaker", "housewife", "famil"), {"Homemaker", "Teacher"}),
    (("doctor", "medical", "nurse", "physician", "clinic"), {"Doctor"}),
    (("freelanc", "creator", "designer", "influencer", "gig"), {"Freelancer"}),
    (("teacher", "educator", "professor", "tutor"), {"Teacher"}),
]
PREMIUM_WORDS = ("premium", "luxury", "affluent", "high income", "high-income", "wealthy")
BUDGET_WORDS = ("budget-conscious", "budget conscious", "low income", "low-income", "price sensitive",
                "price-sensitive", "economy")

CON_THEMES = [
    (r"far too expensive", "Price is far above what they can spend"),
    (r"above my budget", "Price is above their budget"),
    (r"too advanced", "The technology feels too advanced for them"),
    (r"brands i already trust", "They prefer brands they already trust"),
]
PRO_THEMES = [
    (r"well within my budget", "Comfortably within their budget"),
    (r"price fits my budget", "The price fits their budget"),
    (r"interested in", "It matches their interests"),
    (r"trying new technology", "They like trying new technology"),
    (r"features are what i look for", "The features match what tech-minded buyers look for"),
    (r"good value", "It looks like good value for money"),
    (r"reliable and well made", "It looks reliable and well made"),
]
JOURNEY_FIXES = {
    "Search Product": "Improve discoverability: clearer product title, keywords and category placement.",
    "Compare Prices": "Make the value case obvious next to competitors: show what customers get for the price.",
    "Add to Cart": "Strengthen the product page: reviews, clear benefits, photos and a stronger guarantee.",
    "Checkout": "Remove checkout friction: show delivery cost early and offer cash on delivery or EMI.",
    "Payment": "Add more payment options (UPI, wallets, EMI) and reassure customers about returns.",
}


# --------------------------------------------------------------------------- small helpers
def inr(value, *_args) -> str:
    """Format a number as Indian rupees with lakh/crore grouping: 125000 -> ₹1,25,000."""
    try:
        n = float(value)
    except (TypeError, ValueError):
        return "₹0"
    neg, n = n < 0, abs(n)
    whole = int(n)
    digits = str(whole)
    if len(digits) > 3:
        head, tail, parts = digits[:-3], digits[-3:], []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        digits = ",".join(parts + [tail])
    text = "₹" + digits
    if round(n - whole, 2) > 0:
        text += f"{n - whole:.2f}"[1:]
    return ("-" if neg else "") + text


def _rupee(text: str) -> str:
    return str(text).replace("Rs.", "₹").replace("Rs ", "₹")


def _sentence(text: str) -> str:
    text = _rupee(text).strip().rstrip(".")
    return (text[:1].upper() + text[1:] + ".") if text else ""


def seed_for(data: dict) -> int:
    """Stable seed from the product details, so identical input gives identical output."""
    keys = ("name", "category", "description", "target_audience", "price", "features", "usp", "competitors")
    raw = "|".join(str(data.get(k, "")).strip().lower() for k in keys)
    return int(hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8], 16) % 100_000


def infer_tech_level(data: dict) -> str:
    text = " ".join(str(data.get(k, "")) for k in ("name", "description", "features", "usp")).lower()
    hits = sum(1 for w in TECH_WORDS if re.search(rf"(?<![a-z]){re.escape(w)}(?![a-z])", text))
    level = max(BASE_TECH.get(data.get("category"), 0), 2 if hits >= 3 else 1 if hits >= 1 else 0)
    return m6.TECH_LEVELS[level]


def parse_audience(text: str) -> dict:
    """Turn the free-text target audience into filters for the simulated market."""
    t = (text or "").lower()
    occupations: set = set()
    labels = []
    for words, occs in AUDIENCE_RULES:
        if any(w in t for w in words):
            occupations |= occs
            labels.append(sorted(occs)[0] if len(occs) == 1 else words[0])
    age = None
    if m := re.search(r"(\d{2})\s*(?:-|–|—|to)\s*(\d{2})", t):
        lo, hi = sorted((int(m.group(1)), int(m.group(2))))
        age = (lo, hi)
    elif m := re.search(r"(\d{2})\s*\+|(?:above|over|older than)\s*(\d{2})", t):
        age = (int(m.group(1) or m.group(2)), 99)
    elif m := re.search(r"(?:under|below|younger than)\s*(\d{2})", t):
        age = (0, int(m.group(1)))
    budget = "High" if any(w in t for w in PREMIUM_WORDS) else "Low" if any(w in t for w in BUDGET_WORDS) else None
    return {"occupations": occupations or None, "age": age, "budget": budget,
            "recognised": bool(occupations or age or budget)}


def _fits(p: dict, audience: dict) -> bool:
    if audience["occupations"] and p["occupation"] not in audience["occupations"]:
        return False
    if audience["age"] and not audience["age"][0] <= p["age"] <= audience["age"][1]:
        return False
    return not (audience["budget"] and p["budget"] != audience["budget"])


def build_market(audience: dict, n: int, seed: int):
    """n virtual customers that fit the audience (Modules 1, 2 and 4). Returns (users, matched)."""
    rng = random.Random(seed)
    people, tries = [], 0
    while len(people) < n and tries < 12_000:
        tries += 1
        p = m1.generate_persona(rng)
        if _fits(p, audience):
            people.append(p)
    matched = len(people)
    while len(people) < n:  # not enough matches: fill from the general market, and say so
        people.append(m1.generate_persona(rng))
    users = []
    for i, p in enumerate(people, start=1):
        p["user_id"] = f"U{i:03d}"
        users.append(m4.attach_psychology(m2.generate_behavior(p), rng))
    return users, matched


def _round_price(v: float) -> int:
    step = 1 if v < 50 else 5 if v < 200 else 10 if v < 1000 else 50 if v < 10_000 else 100 if v < 100_000 else 1000
    return max(1, int(round(v / step) * step))


def _react(product: dict, users: list, seed: int) -> list:
    return [m6.evaluate_product(product, u, rng=m6.seeded_rng(seed, u["user_id"])) for u in users]


# --------------------------------------------------------------------------- the simulation
_FIELDS = ("name", "category", "description", "target_audience", "price", "features", "usp", "competitors")


def simulate(data: dict, n: int = SIM_USERS) -> dict:
    """Run the whole simulation for a product. Cached, because the result is deterministic."""
    key = tuple(str(data.get(f, "")).strip() for f in _FIELDS)
    return _simulate_cached(key, n)


@lru_cache(maxsize=24)
def _simulate_cached(key: tuple, n: int) -> dict:
    data = dict(zip(_FIELDS, key))
    price = float(data["price"])
    seed = seed_for(data)
    tech = infer_tech_level(data)
    product = m6.make_product(data["name"][:60] or "Product", max(1, int(round(price))),
                              CATEGORY_MAP.get(data["category"], "Shopping"), tech)

    audience = parse_audience(data["target_audience"])
    users, matched = build_market(audience, n, seed)
    by_id = {u["user_id"]: u for u in users}

    reactions = _react(product, users, seed)
    outcomes = [m7.simulate_journey_with_outcome(u, product, m6.seeded_rng(seed, u["user_id"] + "-journey"),
                                                 reaction=r) for u, r in zip(users, reactions)]
    df = pd.DataFrame(reactions)
    analytics = m8.analytics_agent(df, product, outcomes)

    # price test on the SAME customers
    points = sorted({_round_price(price * f) for f in (0.5, 0.7, 0.85, 1.2, 1.5)} | {product["price"]})
    curve = []
    for pt in points:
        rows = _react(dict(product, price=pt), users, seed)
        buyers = sum(1 for r in rows if r["would_buy"])
        curve.append({"price": pt, "intent": round(100 * buyers / n, 1), "buyers": buyers,
                      "revenue_index": pt * buyers})

    if not audience["recognised"]:
        note = "The target audience text did not name a recognisable group, so a general market was simulated."
    elif matched >= n:
        note = f"All {n} simulated customers fit the target audience you described."
    else:
        note = (f"Only {matched} of {n} simulated customers fit the target audience; "
                f"the rest were added from the general market.")
    return {"data": data, "price": price, "seed": seed, "n": n, "product": product, "users": users,
            "by_id": by_id, "reactions": reactions, "df": df, "outcomes": outcomes, "analytics": analytics,
            "curve": curve, "audience_note": note, "matched": matched}


def price_test(sim: dict, prices) -> list:
    """Purchase intent and a revenue index at any prices, on the SAME simulated customers."""
    rows = []
    for pt in sorted({max(1, int(round(float(x)))) for x in prices}):
        reactions = _react(dict(sim["product"], price=pt), sim["users"], sim["seed"])
        buyers = sum(1 for r in reactions if r["would_buy"])
        rows.append({"price": pt, "intent": round(100 * buyers / sim["n"], 1), "buyers": buyers,
                     "revenue_index": pt * buyers,
                     "avg_rating": round(sum(r["rating"] for r in reactions) / len(reactions), 2)})
    return rows


# --------------------------------------------------------------------------- derived numbers
def sentiment_of(sim: dict) -> dict:
    r = sim["df"]["rating"]
    return scoring.normalize_sentiment((r >= 4).sum(), (r == 3).sum(), (r <= 2).sum())


def completeness_penalty(data: dict) -> int:
    """Points removed when the product details are too thin for customers to judge fairly."""
    penalty = 0
    if len(str(data.get("usp", ""))) < 20:
        penalty += 5
    if len(str(data.get("description", ""))) < 60:
        penalty += 5
    if len(_split_items(str(data.get("features", "")))) < 3:
        penalty += 3
    return penalty


def interest_score(sim: dict) -> int:
    """0-100: half purchase intent, half average rating (1-5 rescaled), minus a completeness penalty."""
    intent = float(sim["analytics"]["purchase_intent"])
    rating = float(sim["analytics"]["average_rating"])
    raw = 0.5 * intent + 0.5 * (rating - 1) / 4 * 100 - completeness_penalty(sim["data"])
    return int(round(scoring.clamp(raw, 0, 100)))


def _theme_counts(reactions: list, key: str, themes: list) -> list:
    """How many customers mention each theme (a customer counts once per theme)."""
    counts = []
    for pattern, label in themes:
        c = sum(1 for r in reactions if any(re.search(pattern, x, re.I) for x in r[key]))
        counts.append({"theme": label, "pattern": pattern, "customers": c,
                       "pct": round(100 * c / len(reactions), 1)})
    return sorted([c for c in counts if c["customers"]], key=lambda c: c["customers"], reverse=True)


def _records(df: pd.DataFrame, col: str) -> list:
    return [{"label": str(r[col]), "users": int(r["users"]), "intent": float(r["purchase_intent"]),
             "avg_rating": float(r["avg_rating"])} for _, r in df.iterrows()]


def evidence(sim: dict) -> dict:
    """The simulation numbers shown beside the analysis (JSON-safe)."""
    a = sim["analytics"]
    best = max(sim["curve"], key=lambda c: c["revenue_index"])
    funnel = a["funnel"]
    return {
        "label": "Rule-based synthetic simulation from the Synthetic User Platform (Modules 1-8). "
                 "Not real survey data.",
        "n": sim["n"], "matched": sim["matched"], "audience_note": sim["audience_note"],
        "tech_level": sim["product"]["tech_level"],
        "purchase_intent": float(a["purchase_intent"]), "avg_rating": float(a["average_rating"]),
        "segments": {"occupation": _records(a["by_occupation"], "occupation"),
                     "budget": _records(a["by_budget"], "budget"),
                     "price_sensitivity": _records(a["by_price_sensitivity"], "price_sensitivity")},
        "price_curve": sim["curve"], "best_revenue_price": best["price"],
        "funnel": [{"step": r["step"], "reached": int(r["reached"]), "passed": int(r["passed"]),
                    "drop_off_pct": float(r["drop_off_pct"])} for _, r in funnel.iterrows()],
        "drop_step": a.get("drop_step"),
        "objections": [{"text": c["theme"], "pct": c["pct"]} for c in _theme_counts(sim["reactions"], "cons", CON_THEMES)],
        "motivations": [{"text": c["theme"], "pct": c["pct"]} for c in _theme_counts(sim["reactions"], "pros", PRO_THEMES)],
    }


# --------------------------------------------------------------------------- personas
def _first(name: str) -> str:
    """First name only. Handles 'Priya Nair' and older saved names like 'Priya_123'."""
    return re.split(r"[ _]", str(name).strip())[0]


def display_name(name: str) -> str:
    """Full name for display; older saved names like 'Priya_123' lose the number."""
    return re.sub(r"_\d+$", "", str(name)).replace("_", " ").strip()


def pick_personas(sim: dict, k: int = 5) -> list:
    """Five different customers: the keenest, the least convinced, and three typical ones."""
    rs = sim["reactions"]
    chosen = []

    def add(r):
        if r is not None and r["user_id"] not in {c["user_id"] for c in chosen}:
            chosen.append(r)

    add(max(rs, key=lambda r: (r["rating"], r["would_buy"], r["user_id"])))
    add(min(rs, key=lambda r: (r["rating"], r["would_buy"], r["user_id"])))
    mean = sum(r["rating"] for r in rs) / len(rs)
    by_occ: dict = {}
    for r in rs:
        by_occ.setdefault(r["occupation"], []).append(r)
    used = {c["occupation"] for c in chosen}
    for occ in sorted(by_occ, key=lambda o: -len(by_occ[o])):
        if len(chosen) >= k:
            break
        if occ not in used:
            add(min(by_occ[occ], key=lambda r: (abs(r["rating"] - mean), r["user_id"])))
            used.add(occ)
    for r in sorted(rs, key=lambda r: (abs(r["rating"] - mean), r["user_id"])):  # top up if too few occupations
        if len(chosen) >= k:
            break
        add(r)
    return chosen[:k]


def _reaction_text(first: str, r: dict, price: float) -> str:
    if r["rating"] >= 5:
        return f"{first} is enthusiastic. This looks like something they would pick up soon."
    if r["rating"] == 4 and r["would_buy"]:
        return f"{first} likes it and would probably buy it at {inr(price)}."
    if r["rating"] == 4:
        return f"{first} likes it, but the price or fit holds them back from buying right away."
    if r["rating"] == 3:
        return f"{first} is on the fence and would want more proof before deciding."
    if r["rating"] == 2:
        return f"{first} is not convinced at this price and would look at alternatives."
    return f"{first} would pass on this product."


def build_personas(sim: dict, k: int = 5) -> list:
    personas = []
    for r in pick_personas(sim, k):
        u = sim["by_id"][r["user_id"]]
        first = _first(u["name"])
        mem = m3.UserMemory(u["user_id"])
        talk = m5.run_interview(u, ["What do you expect from this product?", "What is your shopping budget?"], mem)
        positives = [_sentence(x) for x in r["pros"]] or [_sentence(f"It suits a {u['behavior'].lower()} shopper")]
        concerns = [_sentence(x) for x in r["cons"]] or ["No strong concerns."]
        personas.append({
            "name": first,
            "profile": (f"{first}, {u['age']}, {u['occupation'].lower()} from {u['city']}. Everyday budget around "
                        f"{inr(u['budget_amount'])}. Shopping style: {u['behavior'].lower()}. "
                        f"Interested in {u['interest'].lower()}."),
            "reaction": _reaction_text(first, r, sim["price"]),
            "positives": positives[:4],
            "concerns": concerns[:4],
            "purchase_interest": "High" if r["rating"] >= 4 else "Medium" if r["rating"] == 3 else "Low",
            "would_buy": bool(r["would_buy"]),
            "quote": _rupee(talk[0]["answer"]),
            "budget_statement": _rupee(talk[1]["answer"]),
        })
    return personas


# --------------------------------------------------------------------------- analysis text
def _split_items(text: str) -> list:
    return [p for p in re.split(r"[,\n;•]+", text or "") if p.strip()]


def _best_segments(ev: dict, limit: int = 2) -> list:
    rows = [(f"{r['label']} customers", r) for r in ev["segments"]["occupation"] if r["users"] >= 5]
    return sorted(rows, key=lambda x: (-x[1]["intent"], -x[1]["avg_rating"]))[:limit]


def build_analysis_parts(data: dict, sim: dict, ev: dict, sentiment: dict, score: int) -> dict:
    """Strengths, problems, improvements and the market opportunity, from the simulation and the inputs."""
    price = sim["price"]
    n = sim["n"]
    usp, features, competitors = data.get("usp", ""), _split_items(data.get("features", "")), data.get("competitors", "")
    strengths, problems, improvements = [], [], []

    for m in ev["motivations"][:3]:
        strengths.append(f"{m['text']}: {m['pct']:.0f}% of simulated customers.")
    for label, seg in _best_segments(ev):
        if seg["intent"] > 0:
            strengths.append(f"{label} respond best: {seg['intent']:.0f}% would buy at {inr(price)}.")
    if len(usp) >= 20:
        strengths.append(f"A stated unique selling point: “{usp[:110]}{'…' if len(usp) > 110 else ''}”")
    if len(features) >= 3:
        strengths.append(f"A concrete feature list ({len(features)} features) that customers can compare.")

    for o in ev["objections"][:3]:
        problems.append(f"{o['text']}: {o['pct']:.0f}% of simulated customers.")
    if ev["drop_step"]:
        drop = next((f for f in ev["funnel"] if f["step"] == ev["drop_step"]), None)
        extra = f" ({drop['drop_off_pct']:.0f}% of those who reach it)" if drop else ""
        problems.append(f"Most customers who abandon the shopping journey leave at “{ev['drop_step']}”{extra}.")
    if len(usp) < 20:
        problems.append("The unique selling point is missing or very short, so customers may not see why to choose this.")
    if len(data.get("description", "")) < 60:
        problems.append("The description is very short; customers need more detail to judge the product.")
    if price > LOW_BUDGET_NOTE_PRICE:
        problems.append(f"At {inr(price)} the price is above the everyday budgets in the simulated market "
                        f"(up to {inr(LOW_BUDGET_NOTE_PRICE)}), so affordability dominates the result.")
    if not problems:
        problems.append("No strong objections appeared in the simulation. Confirm this with real customers.")

    # improvements
    current = next((c for c in ev["price_curve"] if c["price"] == sim["product"]["price"]), None)
    if current and any(re.search("budget|expensive", o["text"], re.I) for o in ev["objections"]):
        cheaper = [c for c in ev["price_curve"] if c["price"] < current["price"] and c["intent"] >= current["intent"] + 8]
        if cheaper:
            c = max(cheaper, key=lambda c: c["price"])
            improvements.append(f"Test a lower price: at {inr(c['price'])} simulated purchase intent rises from "
                                f"{current['intent']:.0f}% to {c['intent']:.0f}%.")
        improvements.append("Add an entry-level version or an EMI / bundle offer so more budgets can say yes.")
    if any("advanced" in o["text"] for o in ev["objections"]):
        improvements.append("Simplify first use: guided setup, a basic mode and clear help for less technical buyers.")
    if any("trust" in o["text"] for o in ev["objections"]):
        improvements.append("Build trust: reviews, a clear warranty, a money-back guarantee and credible endorsements.")
    if ev["drop_step"] in JOURNEY_FIXES:
        improvements.append(JOURNEY_FIXES[ev["drop_step"]])
    best = _best_segments(ev, 1)
    if best and best[0][1]["intent"] > 0:
        improvements.append(f"Aim early marketing at {best[0][0].lower()}, who show the strongest interest.")
    if len(usp) < 20:
        improvements.append("Rewrite the USP as one sentence a customer could repeat to a friend.")
    if not competitors:
        improvements.append("Add competitor details so the next analysis can position the product against real alternatives.")
    if len(features) < 3:
        improvements.append("List at least three concrete features so customers can judge what they get.")
    if not improvements:
        improvements.append("Keep the current price and positioning, then validate with a small real-customer pilot.")

    reach = round(100 * sum(1 for r in sim["reactions"] if r["rating"] >= 3) / n)
    buyers = ev["purchase_intent"]
    level = "High" if reach >= 60 else "Medium" if reach >= 35 else "Low"
    seg_text = ", ".join(f"{label.lower()} ({seg['intent']:.0f}%)" for label, seg in _best_segments(ev) if seg["intent"] > 0)
    assessment = (f"{reach}% of the {n} simulated customers showed at least moderate interest, and {buyers:.0f}% "
                  f"would buy at {inr(price)}. " + (f"Strongest segments: {seg_text}. " if seg_text else "") +
                  f"In the price test, the best revenue index is at {inr(ev['best_revenue_price'])}. "
                  f"{ev['audience_note']} This is an indicative, rule-based estimate and not a market-size figure.")
    return {"strengths": strengths[:6], "problems": problems[:6], "improvements": improvements[:7],
            "market_opportunity": {"level": level, "assessment": assessment}}


def _interest_explanation(ev: dict, score: int, level: str, price: float, penalty: int = 0) -> str:
    meaning = {"High": "Most signals are positive.", "Medium": "Reactions are mixed.",
               "Low": "Most customers are not yet convinced."}[level]
    thin = (f" {penalty} points were removed because the product details are thin (short description, "
            f"missing USP or few features), which makes it hard for customers to judge.") if penalty else ""
    return (f"The score blends two simulation results: {ev['purchase_intent']:.0f}% of {ev['n']} simulated "
            f"customers would buy at {inr(price)}, and the average rating was {ev['avg_rating']:.1f} out of 5.{thin} "
            f"A score of {score} is classed as {level.lower()} interest. {meaning}")


def _recommendation(verdict: str, sentiment: dict, score: int, ev: dict, price: float) -> str:
    top = ev["objections"][0]["text"].lower() if ev["objections"] else "the unclear value for money"
    if verdict == "Promising Product":
        return (f"{sentiment['positive']}% of reactions were positive and the interest score is {score}/100. Keep the "
                f"current price and positioning, and confirm the result with real customers before launch.")
    if verdict == "Needs Improvement":
        return (f"Reactions are mixed ({sentiment['positive']}% positive, {sentiment['negative']}% negative). "
                f"The main blocker is that {top}. Fix it, then run the analysis again to see the change.")
    return (f"Only {sentiment['positive']}% of reactions were positive and {sentiment['negative']}% were negative at "
            f"{inr(price)}. The main blocker is that {top}. Change the price, positioning or features before "
            f"launching, then re-test.")


# --------------------------------------------------------------------------- public API
def build_result(data: dict, sim: dict) -> dict:
    ev = evidence(sim)
    sentiment = sentiment_of(sim)
    score = interest_score(sim)
    level = scoring.level_for(score)
    verdict = scoring.verdict_for(score, sentiment["negative"])
    parts = build_analysis_parts(data, sim, ev, sentiment, score)
    return {
        "sentiment": sentiment,
        "purchase_interest": {"score": score, "level": level,
                              "explanation": _interest_explanation(ev, score, level, sim["price"],
                                                                   completeness_penalty(data))},
        "personas": build_personas(sim),
        **parts,
        "recommendation": {"verdict": verdict,
                           "explanation": _recommendation(verdict, sentiment, score, ev, sim["price"])},
        "simulation": ev,
        "disclaimer": DISCLAIMER,
    }


def analyse(data: dict) -> tuple[dict, dict]:
    """(result, meta) for a product, using only the simulation."""
    sim = simulate(data)
    result = build_result(data, sim)
    meta = {"mode": "demo", "model": "", "seed": sim["seed"], "customers": sim["n"],
            "engine": "Synthetic User Platform, Modules 1-8"}
    return result, meta
