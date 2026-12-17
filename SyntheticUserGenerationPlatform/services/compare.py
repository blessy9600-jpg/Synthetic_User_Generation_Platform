"""Side-by-side comparison of two saved analyses."""
from __future__ import annotations

from services.demo_engine import inr

VERDICT_RANK = {"Promising Product": 3, "Needs Improvement": 2, "High Risk": 1}
LEVEL_RANK = {"High": 3, "Medium": 2, "Low": 1}


def _row(label, a, b, a_text=None, b_text=None, higher_is_better=None, note=""):
    """One comparison row. `better` is 'a', 'b' or None (tie, or no 'better' side)."""
    better = None
    if higher_is_better is not None and a != b:
        better = "a" if (a > b) == higher_is_better else "b"
    return {"label": label, "a": a_text if a_text is not None else a, "b": b_text if b_text is not None else b,
            "better": better, "note": note}


def compare(a: dict, b: dict) -> dict:
    """`a` and `b` are analyses as returned by Database.get()."""
    ra, rb = a["result"], b["result"]
    sa, sb = ra["purchase_interest"]["score"], rb["purchase_interest"]["score"]
    pa, pb = ra["sentiment"], rb["sentiment"]
    va, vb = ra["recommendation"]["verdict"], rb["recommendation"]["verdict"]

    metrics = [
        _row("Purchase interest score", sa, sb, f"{sa} / 100", f"{sb} / 100", True),
        _row("Interest level", LEVEL_RANK[ra["purchase_interest"]["level"]], LEVEL_RANK[rb["purchase_interest"]["level"]],
             ra["purchase_interest"]["level"], rb["purchase_interest"]["level"], True),
        _row("Positive sentiment", pa["positive"], pb["positive"], f"{pa['positive']}%", f"{pb['positive']}%", True),
        _row("Neutral sentiment", pa["neutral"], pb["neutral"], f"{pa['neutral']}%", f"{pb['neutral']}%"),
        _row("Negative sentiment", pa["negative"], pb["negative"], f"{pa['negative']}%", f"{pb['negative']}%", False),
        _row("Final recommendation", VERDICT_RANK[va], VERDICT_RANK[vb], va, vb, True),
        _row("Expected price", a["price"], b["price"], inr(a["price"]), inr(b["price"]),
             note="Price is shown for context; a lower price is not automatically better."),
    ]
    sim_a, sim_b = ra.get("simulation"), rb.get("simulation")
    if sim_a and sim_b:
        metrics.append(_row("Simulated purchase intent", sim_a["purchase_intent"], sim_b["purchase_intent"],
                            f"{sim_a['purchase_intent']:.0f}%", f"{sim_b['purchase_intent']:.0f}%", True,
                            "From the rule-based simulation, not from Gemini."))

    gap = abs(sa - sb)
    if gap < 3:
        winner, headline = None, "The two products score about the same."
    elif sa > sb:
        winner, headline = "a", f"{a['product_name']} scores {gap} points higher than {b['product_name']}."
    else:
        winner, headline = "b", f"{b['product_name']} scores {gap} points higher than {a['product_name']}."
    if winner:
        headline += " This compares simulated reactions only and is not a market ranking."

    return {
        "headline": headline, "winner": winner, "gap": gap, "metrics": metrics,
        "strengths": {"a": ra["strengths"], "b": rb["strengths"]},
        "weaknesses": {"a": ra["problems"], "b": rb["problems"]},
        "improvements": {"a": ra["improvements"], "b": rb["improvements"]},
        "chart": {"labels": ["Positive", "Neutral", "Negative"],
                  "a_name": a["product_name"], "b_name": b["product_name"],
                  "a": [pa["positive"], pa["neutral"], pa["negative"]],
                  "b": [pb["positive"], pb["neutral"], pb["negative"]],
                  "a_score": sa, "b_score": sb},
    }
