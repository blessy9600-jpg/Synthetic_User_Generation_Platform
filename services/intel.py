"""Product intelligence built on the existing simulation (no Streamlit, so it is unit-testable).

  market_readiness   AI Market Readiness Score (0-100) from six factors
  persona_cards      richer customer profiles from the simulated market
  competitor_intel   product vs competitors, every line tagged "you" (your input) or "ai" (generated)
  pricing_insights   cost, margin, price sensitivity and scenarios
  launch_scenarios   compare hypothetical launch plans
  assistant_answer   grounded answers for the improvement assistant

Everything is calculated from the saved analysis and the simulated customers. Nothing is invented market data.
"""
from __future__ import annotations

import re

from services import demo_engine as de
from utils.insights import price_grid, product_data

READINESS_BANDS = ((80, "Strong Market Potential"), (60, "Promising with Improvements"),
                   (40, "Needs Further Validation"), (0, "High Market Risk"))
_ORDER = [b[1] for b in READINESS_BANDS][::-1]  # worst -> best
READINESS_NOTE = ("This is an AI-generated assessment based on simulated customers. It is not a statistically "
                  "validated probability of success.")


def _band(score: float) -> str:
    return next(name for floor, name in READINESS_BANDS if score >= floor)


def _items(text: str) -> list:
    return [x.strip() for x in re.split(r"[,\n;•]+", text or "") if x.strip()]


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", "", (text or "").lower()).strip()


def _sim(a: dict, **changes):
    data = dict(product_data(a), **{k: v for k, v in changes.items() if v is not None})
    sim = de.simulate(data)
    return data, sim, de.evidence(sim)


# ------------------------------------------------------------------------------------ market readiness
def market_readiness(a: dict) -> dict:
    r = a["result"]
    data, sim, ev = _sim(a)
    s = r["sentiment"]
    factors = []

    def add(name, weight, points, detail, tip):
        points = max(0.0, min(float(weight), float(points)))
        factors.append({"name": name, "weight": weight, "points": round(points, 1), "detail": detail, "tip": tip,
                        "share": round(points / weight, 2)})

    add("Customer sentiment", 20, 20 * min(s["positive"] / 55, 1),
        f"{s['positive']}% of simulated customers are positive (55% or more earns full marks).",
        "Share what delighted customers: the strongest reasons to buy.")
    score = r["purchase_interest"]["score"]
    add("Purchase interest", 25, 25 * score / 100, f"Purchase interest score is {score} / 100.",
        "Test a lower price or a stronger offer to lift purchase interest.")

    usp, feats = (a["usp"] or "").strip(), _items(a["features"])
    rivals = {_norm(x) for x in _items(a["competitors"])}
    usp_pts = 0 if not usp else 3 if len(usp) < 15 else 6
    feat_pts = 5 * min(len(feats) / 4, 1)
    top_motive = ev["motivations"][0]["pct"] if ev["motivations"] else 0
    resonance = 4 * min(top_motive / 40, 1)
    bits = [("a clear unique selling point" if usp_pts == 6 else "a short USP" if usp_pts else "no USP"),
            f"{len(feats)} feature(s) listed"]
    if ev["motivations"]:
        bits.append(f"{top_motive:.0f}% of customers like '{ev['motivations'][0]['text']}'")
    add("Product uniqueness", 15, usp_pts + feat_pts + resonance, "Based on " + ", ".join(bits) + ".",
        "Write a specific unique selling point and list at least four concrete features.")

    best = max(c["intent"] for c in sim["curve"]) or 1
    now = next((c["intent"] for c in sim["curve"] if c["price"] == sim["product"]["price"]), best)
    add("Pricing suitability", 15, 15 * min(now / best, 1),
        f"At your price {now:.0f}% would buy; the best price tested reaches {best:.0f}%.",
        "Open Smart Pricing to compare nearby price points.")

    general = "did not name" in sim["audience_note"]
    aud_pts = 8 if general else 15 * sim["matched"] / sim["n"]
    add("Target audience suitability", 15, aud_pts,
        "No recognisable audience was named, so a general market was used." if general else sim["audience_note"],
        "Describe your audience with an age range and a type of customer, for example 'college students aged 18-24'.")

    neg_pts = 10 * (1 - min(max(s["negative"] - 15, 0) / 40, 1))
    top_obj = ev["objections"][0] if ev["objections"] else None
    if top_obj and top_obj["pct"] >= 40:
        neg_pts -= 3
    risk = (f"{s['negative']}% are negative" + (f"; the top worry is '{top_obj['text']}' ({top_obj['pct']:.0f}%)"
                                               if top_obj else "") + ".")
    add("Product risks", 10, neg_pts, risk, "Address the biggest customer worry on the product page and in the pitch.")

    total = round(sum(f["points"] for f in factors))
    category, capped = _band(total), False
    verdict = r["recommendation"]["verdict"]
    ceiling = {"High Risk": "Needs Further Validation", "Needs Improvement": "Promising with Improvements"}.get(verdict)
    if ceiling and _ORDER.index(category) > _ORDER.index(ceiling):
        category, capped = ceiling, True

    strengths = [f"{f['name']}: {f['detail']}" for f in factors if f["share"] >= 0.75] + list(r["strengths"][:3])
    weaknesses = [f"{f['name']}: {f['detail']}" for f in factors if f["share"] < 0.5] + list(r["problems"][:3])
    improvements = [f["tip"] for f in sorted(factors, key=lambda f: f["share"]) if f["share"] < 0.75][:3]
    improvements += [i for i in r["improvements"] if i not in improvements][:3]
    return {"score": total, "category": category, "capped": capped, "verdict": verdict, "factors": factors,
            "strengths": strengths[:6] or ["No factor scored strongly yet."], "weaknesses": weaknesses[:6] or
            ["No major weakness found."], "improvements": improvements[:6], "note": READINESS_NOTE}


# ------------------------------------------------------------------------------------ personas
def _age_group(age: int) -> str:
    return "Under 18" if age < 18 else "18-24" if age <= 24 else "25-34" if age <= 34 else "35-44" if age <= 44 \
        else "45-54" if age <= 54 else "55+"


def persona_cards(a: dict, count: int = 6) -> list:
    """Fictional customer profiles drawn from the simulated market for this product."""
    _, sim, _ = _sim(a)
    picks = de.pick_personas(sim, count)
    cards = []
    for r, p in zip(picks, de.build_personas(sim, count)):
        u = sim["by_id"][r["user_id"]]
        cards.append({
            "name": de.display_name(u["name"]), "age_group": _age_group(u["age"]), "age": u["age"], "occupation": u["occupation"],
            "city": u["city"], "budget": u["budget_amount"],
            "shopping": f"{u['behavior']} shopper, interested in {u['interest'].lower()}. Everyday budget around "
                        f"{de.inr(u['budget_amount'])}.",
            "expectation": p["quote"], "concerns": p["concerns"], "motivations": p["positives"],
            "feedback": p["reaction"], "purchase_interest": p["purchase_interest"], "would_buy": p["would_buy"],
        })
    return cards


# ------------------------------------------------------------------------------------ competitor intelligence
def clean_rivals(rows: list) -> list:
    out = []
    for r in rows or []:
        name = str(r.get("name") or "").strip()
        if not name or name.lower() == "nan":
            continue
        try:
            price = float(r.get("price")) if r.get("price") not in (None, "") and str(r.get("price")) != "nan" else None
        except (TypeError, ValueError):
            price = None
        if price is not None and price <= 0:
            price = None

        def text(k):
            v = r.get(k)
            return "" if v is None or str(v) == "nan" else str(v).strip()[:300]
        out.append({"name": name[:80], "product": text("product"), "price": price,
                    "features": text("features"), "advantages": text("advantages")})
    return out[:6]


def competitor_intel(a: dict, rivals: list) -> dict:
    rivals = clean_rivals(rivals)
    if not rivals:
        raise ValueError("Add at least one competitor with a name.")
    _, sim, ev = _sim(a)
    r = a["result"]
    mine = {_norm(f): f for f in _items(a["features"])}
    theirs = {x["name"]: {_norm(f): f for f in _items(x["features"])} for x in rivals}
    all_rival = {k for d in theirs.values() for k in d}

    matrix = []
    for key in sorted(set(mine) | all_rival):
        label = mine.get(key) or next(d[key] for d in theirs.values() if key in d)
        matrix.append({"Feature": label.capitalize(), a["product_name"]: key in mine,
                       **{x["name"]: key in theirs[x["name"]] for x in rivals}})

    adv, comp_adv, gaps = [], [], []
    for key, label in mine.items():
        if key not in all_rival:
            adv.append({"text": f"Only you list '{label}'.", "source": "you"})
    prices = [x["price"] for x in rivals if x["price"]]
    price = float(a["price"])
    avg = sum(prices) / len(prices) if prices else None
    pricing = []
    for x in rivals:
        if x["price"]:
            diff = price - x["price"]
            pricing.append({"Competitor": x["name"], "Their price": x["price"], "Your price": price,
                            "Difference": diff, "Difference %": round(100 * diff / x["price"], 1)})
        for key, label in theirs[x["name"]].items():
            if key not in mine:
                comp_adv.append({"text": f"{x['name']} offers '{label}', which you do not list.", "source": "you"})
                gaps.append(label)
        if x["advantages"]:
            comp_adv.append({"text": f"{x['name']}: {x['advantages']}", "source": "you"})
        if x["price"] and x["price"] < price:
            comp_adv.append({"text": f"{x['name']} is cheaper by {de.inr(price - x['price'])}.", "source": "you"})
    if avg and price < avg * 0.95:
        adv.append({"text": f"Your price is {100 * (avg - price) / avg:.0f}% below the competitor average of "
                            f"{de.inr(avg)}.", "source": "you"})
    if a["usp"]:
        adv.append({"text": f"Your stated USP: {a['usp']}", "source": "you"})
    for s_ in r["strengths"][:2]:
        adv.append({"text": s_, "source": "ai"})

    opp = []
    if a["usp"]:
        opp.append({"text": "Lead every message with your USP; it is the clearest difference from the others.", "source": "ai"})
    for o in ev["objections"][:2]:
        opp.append({"text": f"{o['pct']:.0f}% of simulated customers worry about '{o['text']}'. "
                            "Solve it visibly and you stand out from rivals who ignore it.", "source": "ai"})
    for m in ev["motivations"][:2]:
        opp.append({"text": f"{m['pct']:.0f}% of simulated customers like '{m['text']}'. Make it your headline benefit.",
                    "source": "ai"})
    best = max((s for s in ev["segments"]["occupation"] if s["users"] >= 5), key=lambda s: s["intent"], default=None)
    if best:
        opp.append({"text": f"{best['label']} respond best ({best['intent']:.0f}% would buy). "
                            "Target them first, where rivals may be weaker.", "source": "ai"})

    recs = []
    if avg and price > avg * 1.15:
        recs.append({"text": f"You are priced {100 * (price - avg) / avg:.0f}% above the average rival. "
                             "Justify it with a visible benefit or test a lower price.", "source": "ai"})
    elif avg and price < avg * 0.75:
        recs.append({"text": "You are well below rivals. Test whether a higher price still sells.", "source": "ai"})
    for g in list(dict.fromkeys(gaps))[:2]:
        recs.append({"text": f"Consider adding '{g}' if customers ask for it. Rivals already offer it.", "source": "ai"})
    recs.append({"text": "Check the rivals' real prices and features on their own sites before relying on this table.",
                 "source": "ai"})
    return {"rivals": rivals, "matrix": matrix, "pricing": pricing, "avg_price": avg, "advantages": adv,
            "competitor_advantages": comp_adv, "opportunities": opp, "recommendations": recs,
            "note": "Lines tagged 'You entered' come from your input. Lines tagged 'AI suggestion' are generated "
                    "from the simulation and are not verified facts about any competitor."}


# ------------------------------------------------------------------------------------ pricing
def pricing_insights(a: dict, price: float, cost: float, audience: str | None = None, category: str | None = None,
                     competitor_prices: list | None = None) -> dict:
    if price <= 0:
        raise ValueError("Price must be above zero.")
    if cost < 0:
        raise ValueError("Cost cannot be negative.")
    comp = [float(p) for p in (competitor_prices or []) if p and float(p) > 0]
    data, sim, ev = _sim(a, price=float(price), target_audience=(audience or None), category=(category or None))
    wide = de.price_test(sim, price_grid(price, 0.5, 1.5, 11) + [price])
    for row in wide:
        row["margin"] = row["price"] - cost
        row["profit_index"] = (row["price"] - cost) * row["buyers"]
    best_profit = max(wide, key=lambda r: (r["profit_index"], -r["price"]))
    best_rev = max(wide, key=lambda r: (r["revenue_index"], -r["price"]))
    best_intent = max(wide, key=lambda r: (r["intent"], -r["price"]))
    now = next(r for r in wide if r["price"] == max(1, int(round(price))))

    wanted = [("Lower price (-15%)", price * 0.85), ("Your price", price), ("Higher price (+15%)", price * 1.15),
              ("Best profit price", best_profit["price"]), ("Best revenue price", best_rev["price"])]
    if comp:
        wanted.append(("Match competitor average", sum(comp) / len(comp)))
    seen, scenarios = set(), []
    for label, p in wanted:
        row = de.price_test(sim, [p])[0]
        key = row["price"]
        row = dict(row, margin=row["price"] - cost, profit_index=(row["price"] - cost) * row["buyers"], scenario=label)
        row["margin_pct"] = round(100 * row["margin"] / row["price"], 1)
        if key in seen:  # same price under another label: merge the label
            scenarios[[s["price"] for s in scenarios].index(key)]["scenario"] += f" / {label}"
            continue
        seen.add(key)
        scenarios.append(row)

    lo = de.price_test(sim, [price * 0.9])[0]["intent"]
    hi = de.price_test(sim, [price * 1.1])[0]["intent"]
    per10 = round((lo - hi) / 2, 1)
    sens = "High" if per10 >= 8 else "Medium" if per10 >= 3 else "Low"
    margin = price - cost
    margin_pct = round(100 * margin / price, 1)

    if cost >= price:
        suit = "Below cost"
    elif margin_pct < 15:
        suit = "Margin too thin"
    elif now["intent"] < 0.6 * best_intent["intent"]:
        suit = "Priced too high for this audience"
    elif now["intent"] >= 0.9 * best_intent["intent"]:
        suit = "Well suited"
    else:
        suit = "Acceptable, with room to improve"

    risks = []
    if cost >= price:
        risks.append("The price does not cover your cost, so every sale loses money.")
    elif margin_pct < 20:
        risks.append(f"The margin is only {margin_pct:.0f}%. Discounts or returns could remove the profit.")
    if sens == "High":
        risks.append(f"Customers are price sensitive: each 10% price rise costs about {per10:.0f} points of purchase intent.")
    if comp and price > 1.15 * (sum(comp) / len(comp)):
        risks.append("You are priced more than 15% above the competitor average you entered.")
    if now["intent"] < 25:
        risks.append(f"Only {now['intent']:.0f}% of simulated customers would buy at this price.")
    recs = []
    if best_profit["price"] != now["price"]:
        recs.append(f"Test {de.inr(best_profit['price'])}. It gives the highest simulated profit index "
                    f"({best_profit['intent']:.0f}% would buy, margin {de.inr(best_profit['margin'])}).")
    if sens == "Low" and margin_pct < 40:
        recs.append("Demand is not very price sensitive, so you may be able to raise the price slightly.")
    if sens == "High":
        recs.append("Protect volume: bundle features or offer a smaller, cheaper version instead of a deep discount.")
    recs.append("Confirm with a real price test (two prices shown to real customers) before committing.")
    return {"data": data, "price": float(price), "cost": float(cost), "margin": margin, "margin_pct": margin_pct,
            "markup_pct": round(100 * margin / cost, 1) if cost else None, "suitability": suit, "sensitivity": sens,
            "drop_per_10pct": per10, "now": now, "best_profit": best_profit, "best_revenue": best_rev,
            "scenarios": scenarios, "curve": wide, "risks": risks or ["No major pricing risk found."],
            "recommendations": recs, "competitor_avg": (sum(comp) / len(comp)) if comp else None,
            "note": "Suggested prices come from simulated customers and your cost, and only prices within 50% of yours are tested. "
                    "They are not verified market prices."}


# ------------------------------------------------------------------------------------ launch scenarios
STRATEGIES = {
    "Social media ads": {"keywords": ("student", "young", "gadget", "fashion", "app", "professional"),
                         "cost": "Medium", "note": "Fast reach and easy to target by age; needs an ad budget."},
    "Influencer partnerships": {"keywords": ("student", "young", "fashion", "fitness", "lifestyle", "gadget"),
                                "cost": "Medium to high", "note": "Builds trust quickly; results vary by creator."},
    "College campus activation": {"keywords": ("student", "college", "campus"), "cost": "Low",
                                  "note": "Cheap and personal; reaches only the campuses you visit."},
    "Content marketing and SEO": {"keywords": ("professional", "software", "learning", "finance", "adult"),
                                  "cost": "Low", "note": "Slow to start but cheap per customer over time."},
    "Referral programme": {"keywords": ("family", "community", "student", "young"), "cost": "Low",
                           "note": "Happy customers bring friends; needs a good product first."},
    "Retail and offline stores": {"keywords": ("family", "food", "home", "adult", "parent"), "cost": "High",
                                  "note": "Reaches less online shoppers; stock and shelf costs are high."},
}


def launch_scenarios(a: dict, scenarios: list) -> list:
    out = []
    for sc in scenarios:
        name = (sc.get("name") or "Scenario").strip()[:40]
        base_price = float(sc.get("price") or a["price"])
        disc = max(0.0, min(float(sc.get("discount_pct") or 0), 50.0))
        eff = max(1.0, round(base_price * (1 - disc / 100), 2))
        data = dict(product_data(a), price=eff, target_audience=(sc.get("audience") or a["target_audience"]).strip(),
                    features=(sc.get("features") or a["features"]).strip())
        result, _ = de.analyse(data)
        sim = de.simulate(data)
        ev = de.evidence(sim)
        strat = STRATEGIES.get(sc.get("strategy"), STRATEGIES["Social media ads"])
        blob = f"{data['target_audience']} {data['category']}".lower()
        hit = any(k in blob for k in strat["keywords"])
        pi = result["purchase_interest"]
        out.append({
            "name": name, "price": eff, "list_price": base_price, "discount_pct": disc, "audience": data["target_audience"],
            "strategy": sc.get("strategy") or "Social media ads", "strategy_fit": "Strong fit" if hit else "Weaker fit",
            "strategy_cost": strat["cost"], "strategy_note": strat["note"],
            "score": pi["score"], "level": pi["level"], "intent": ev["purchase_intent"],
            "interested_per_1000": round(ev["purchase_intent"] * 10), "verdict": result["recommendation"]["verdict"],
            "positive": result["sentiment"]["positive"], "negative": result["sentiment"]["negative"],
            "advantages": result["strengths"][:2] + ([f"{sc.get('strategy')} suits this audience."] if hit else []),
            "risks": [f"{o['pct']:.0f}% worry about {o['text']}." for o in ev["objections"][:2]] +
                     ([] if hit else [f"{sc.get('strategy')} may not match this audience well."]),
            "suggestion": (f"Launch with {sc.get('strategy')}; " + ("it matches who you are targeting. " if hit else
                           "consider a channel that matches your audience. ") +
                           (f"Fix first: {result['improvements'][0]}" if result["improvements"] else "")),
        })
    return out


# ------------------------------------------------------------------------------------ assistant
SUGGESTED_QUESTIONS = ["How can I improve this product?", "What features should I add?",
                       "How can I attract college students?", "How can I make the product more affordable?",
                       "What problems might customers face?", "How can I differentiate this product from competitors?"]


def context_summary(a: dict) -> str:
    r = a["result"]
    _, _, ev = _sim(a)
    best = max((s for s in ev["segments"]["occupation"] if s["users"] >= 5), key=lambda s: s["intent"], default=None)
    return "\n".join([
        f"Product: {a['product_name']} ({a['category']}), price Rs. {a['price']:,.0f}.",
        f"Description: {a['description']}", f"Target audience: {a['target_audience']}.",
        f"Features: {a['features'] or 'not given'}. USP: {a['usp'] or 'not given'}. Competitors: {a['competitors'] or 'none'}.",
        f"Simulated result: purchase interest {r['purchase_interest']['score']}/100, sentiment "
        f"{r['sentiment']['positive']}% positive / {r['sentiment']['negative']}% negative, verdict {r['recommendation']['verdict']}.",
        "Strengths: " + "; ".join(r["strengths"][:3]), "Problems: " + "; ".join(r["problems"][:3]),
        "Top objections: " + "; ".join(f"{o['text']} ({o['pct']:.0f}%)" for o in ev["objections"][:3]),
        "Top reasons to buy: " + "; ".join(f"{m['text']} ({m['pct']:.0f}%)" for m in ev["motivations"][:3]),
        f"Best segment: {best['label']} ({best['intent']:.0f}% would buy)." if best else "",
    ])


def assistant_answer(a: dict, question: str) -> dict:
    """A grounded answer built from the saved analysis. Used directly in demo mode and as the fallback for Gemini."""
    q = (question or "").lower()
    r = a["result"]
    data, sim, ev = _sim(a)
    obj, mot = ev["objections"], ev["motivations"]
    lines, topic = [], "general"

    def pts(items):
        return [f"- {i}" for i in items]
    if re.search(r"student|college|young|campus", q):
        topic = "students"
        seg = next((s for s in ev["segments"]["occupation"] if "student" in s["label"].lower()), None)
        if seg:
            lines.append(f"In the simulation {seg['intent']:.0f}% of student customers would buy "
                         f"({seg['users']} simulated students, average rating {seg['avg_rating']:.1f} / 5).")
        pr = de.price_test(sim, [a["price"] * 0.8, a["price"]])
        lines.append(f"Students have small budgets: at {de.inr(pr[0]['price'])} {pr[0]['intent']:.0f}% would buy, "
                     f"against {pr[1]['intent']:.0f}% at {de.inr(pr[1]['price'])}.")
        lines += pts(["Offer a student price or a verified student discount.", "Promote on campus and through student creators.",
                      "Lead with the benefit students like most" + (f": {mot[0]['text']}." if mot else ".")])
    elif re.search(r"afford|cheap|cost|price|discount|expensive", q):
        topic = "price"
        rows = de.price_test(sim, price_grid(float(a["price"]), 0.5, 1.0, 6))
        lines.append("Simulated purchase intent at lower prices:")
        lines += pts([f"{de.inr(x['price'])}: {x['intent']:.0f}% would buy" for x in rows])
        lines += pts(["Offer a smaller or simpler version at a lower price.", "Use the Smart Pricing page to check the margin "
                      "before cutting the price."])
    elif re.search(r"feature|add|include|missing", q):
        topic = "features"
        lines.append("Add features that answer the concerns customers raised:")
        lines += pts([f"{o['text']} ({o['pct']:.0f}% of simulated customers)" for o in obj[:3]] or
                     ["No strong objections appeared, so protect what customers already like."])
        if a["features"]:
            lines.append(f"Keep and highlight what you have: {a['features']}.")
    elif re.search(r"problem|issue|concern|risk|complain|worry|reject", q):
        topic = "problems"
        lines.append("What customers may struggle with:")
        lines += pts(r["problems"][:4] or [f"{o['text']}" for o in obj[:3]])
    elif re.search(r"differ|compet|stand out|unique|better than", q):
        topic = "differentiation"
        lines.append(f"Your stated USP is: {a['usp'] or 'not written yet. Write one first.'}")
        lines += pts([f"Make '{m['text']}' your headline. {m['pct']:.0f}% of simulated customers like it." for m in mot[:2]])
        lines += pts([f"Fix '{o['text']}' publicly. {o['pct']:.0f}% worry about it." for o in obj[:1]])
        if a["competitors"]:
            lines.append(f"Open Competitor Intelligence to compare against {a['competitors']}.")
    else:
        topic = "improve"
        lines.append("The most useful improvements from the analysis:")
        lines += pts(r["improvements"][:5])
    lines.append("This advice comes from simulated customers, so check it with real ones before acting.")
    return {"text": "\n".join(lines), "topic": topic, "source": "analysis"}
