"""Competitor benchmark: positions the product against competitor prices and ratings the user enters."""
from __future__ import annotations


def clean_rows(rows: list) -> list[dict]:
    """Keep rows with a name and a positive price. Ratings are optional (1-5)."""
    out = []
    for r in rows:
        name = str(r.get("name") or "").strip()[:60]
        try:
            price = float(r.get("price"))
        except (TypeError, ValueError):
            continue
        if not name or price <= 0:
            continue
        try:
            rating = float(r.get("rating"))
            rating = rating if 1 <= rating <= 5 else None
        except (TypeError, ValueError):
            rating = None
        out.append({"name": name, "price": price, "rating": rating})
    return out


def position(price: float, rating: float, rivals: list[dict]) -> dict:
    """Where the product sits against its rivals, in plain language."""
    rivals = clean_rows(rivals)
    if not rivals:
        raise ValueError("Add at least one competitor with a price.")
    prices = sorted(r["price"] for r in rivals)
    avg = sum(prices) / len(prices)
    cheaper_than = sum(1 for p in prices if price < p)
    gap = 100 * (price - avg) / avg
    rated = [r["rating"] for r in rivals if r["rating"]]
    avg_rating = sum(rated) / len(rated) if rated else None
    if gap <= -15:
        price_tag = "Budget"
    elif gap >= 15:
        price_tag = "Premium"
    else:
        price_tag = "Mid-market"
    notes = [f"Your price is {abs(gap):.0f}% {'below' if gap < 0 else 'above'} the competitor average "
             f"(Rs. {avg:,.0f}) and cheaper than {cheaper_than} of {len(prices)} competitors."]
    quadrant = "Unknown"
    if avg_rating is not None:
        better = rating >= avg_rating
        quadrant = {("Budget", True): "Value leader", ("Budget", False): "Cheap but weaker",
                    ("Mid-market", True): "Strong contender", ("Mid-market", False): "At risk",
                    ("Premium", True): "Premium leader", ("Premium", False): "Overpriced"}[(price_tag, better)]
        notes.append(f"The simulated rating ({rating:.1f} / 5) is {'above' if better else 'below'} the competitor "
                     f"average you entered ({avg_rating:.1f} / 5).")
        if quadrant == "Overpriced":
            notes.append("A premium price with a lower rating is the riskiest position. Improve the product or lower the price.")
        elif quadrant == "Value leader":
            notes.append("Lower price with a better rating is a strong position. Make sure margins still work.")
    return {"price_tag": price_tag, "quadrant": quadrant, "price_gap_pct": round(gap, 1), "avg_price": round(avg),
            "avg_rating": avg_rating, "notes": notes, "rivals": rivals}
