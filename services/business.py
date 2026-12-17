"""Business case: turns simulated purchase intent into a revenue, profit and break-even forecast.

Every number depends on assumptions the user enters. Stated purchase intent is not real sales, so the model
applies an 'intent-to-purchase conversion' factor (default 30%) and shows Low / Base / High scenarios.
"""
from __future__ import annotations

SCENARIOS = {"Low": 0.6, "Base": 1.0, "High": 1.4}


def forecast(intent_pct: float, price: float, market_size: int, reach_pct: float, conversion_pct: float,
             unit_cost: float, fixed_cost: float, months: int = 12, ramp_months: int = 3,
             scenario: str = "Base", monthly_marketing: float = 0.0) -> dict:
    """Monthly forecast. Returns {'rows': [...], 'summary': {...}}."""
    if market_size < 0 or not 0 <= reach_pct <= 100 or not 0 <= conversion_pct <= 100:
        raise ValueError("Check the market size and percentages.")
    if price <= 0 or unit_cost < 0 or fixed_cost < 0 or monthly_marketing < 0:
        raise ValueError("Price must be above zero and costs cannot be negative.")
    months = max(1, min(int(months), 60))
    factor = SCENARIOS[scenario]
    reachable = market_size * reach_pct / 100
    total_buyers = min(reachable, reachable * intent_pct / 100 * conversion_pct / 100 * factor)
    ramp = max(1, int(ramp_months))
    weights = [min(1.0, (m + 1) / ramp) for m in range(months)]
    scale = total_buyers / sum(weights) if sum(weights) else 0
    rows, cum_profit, cum_units, break_even = [], -fixed_cost, 0.0, None
    for m, w in enumerate(weights, start=1):
        units = scale * w
        revenue = units * price
        cost = units * unit_cost + monthly_marketing
        profit = revenue - cost
        cum_profit += profit
        cum_units += units
        if break_even is None and cum_profit >= 0:
            break_even = m
        rows.append({"month": m, "units": round(units), "revenue": round(revenue), "cost": round(cost),
                     "profit": round(profit), "cumulative_profit": round(cum_profit)})
    revenue = sum(r["revenue"] for r in rows)
    margin = price - unit_cost
    summary = {"scenario": scenario, "units": round(cum_units), "revenue": revenue,
               "profit": rows[-1]["cumulative_profit"], "break_even_month": break_even,
               "unit_margin": round(margin, 2), "margin_pct": round(100 * margin / price, 1),
               "break_even_units": None if margin <= 0 else round(fixed_cost / margin) if fixed_cost else 0,
               "reachable_customers": round(reachable)}
    return {"rows": rows, "summary": summary}


def all_scenarios(**kwargs) -> dict:
    return {name: forecast(scenario=name, **kwargs) for name in SCENARIOS}
