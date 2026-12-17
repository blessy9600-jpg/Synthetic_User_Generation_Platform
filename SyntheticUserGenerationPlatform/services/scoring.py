"""Shared scoring rules and cleaning helpers, used by both the demo engine and the Gemini service."""
from __future__ import annotations

HIGH_SCORE = 65
MEDIUM_SCORE = 40
LEVELS = ("Low", "Medium", "High")
VERDICTS = ("Promising Product", "Needs Improvement", "High Risk")


def level_for(score: float) -> str:
    """Interest classification from a 0-100 purchase-interest score."""
    if score >= HIGH_SCORE:
        return "High"
    if score >= MEDIUM_SCORE:
        return "Medium"
    return "Low"


def verdict_for(score: float, negative: float) -> str:
    """Final recommendation from the score and the negative-sentiment share."""
    if score < MEDIUM_SCORE or negative >= 55:
        return "High Risk"          # low interest, or most reactions are negative
    if score >= 60 and negative <= 30:
        return "Promising Product"
    return "Needs Improvement"


def clamp(value, low, high):
    return max(low, min(high, value))


def normalize_sentiment(positive, neutral, negative) -> dict:
    """Return whole-number percentages that always add up to exactly 100."""
    raw = [max(0.0, float(positive or 0)), max(0.0, float(neutral or 0)), max(0.0, float(negative or 0))]
    total = sum(raw)
    if total <= 0:
        return {"positive": 34, "neutral": 33, "negative": 33}
    exact = [v * 100 / total for v in raw]
    floors = [int(v) for v in exact]
    # largest-remainder method so the parts sum to 100
    for i in sorted(range(3), key=lambda i: exact[i] - floors[i], reverse=True)[: 100 - sum(floors)]:
        floors[i] += 1
    return {"positive": floors[0], "neutral": floors[1], "negative": floors[2]}


def clean_text(value, limit: int = 600) -> str:
    text = " ".join(str(value or "").split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def clean_list(values, limit: int = 8, item_limit: int = 300) -> list[str]:
    out = []
    for v in values or []:
        text = clean_text(v, item_limit)
        if text:
            out.append(text)
    return out[:limit]
