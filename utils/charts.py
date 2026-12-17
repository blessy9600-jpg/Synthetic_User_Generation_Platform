"""Plotly figures. Palette validated for colour-blind safety: blue / violet / rose."""
from __future__ import annotations

import plotly.graph_objects as go

POS, NEU, NEG = "#2563C9", "#5B93F0", "#E0457B"
INK, MUTED, GRID = "#101A2E", "#56637E", "#E8EEF8"
FONT = dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", color=INK, size=13)


def apply_theme(t: dict) -> None:
    """Recolour every chart for the chosen theme (called once per page run)."""
    global POS, NEU, INK, MUTED, GRID, FONT
    POS, NEU, INK, MUTED, GRID = t["accent"], t["accent2"], t["ink"], t["muted"], t["bar"]
    FONT = dict(family="Plus Jakarta Sans, Segoe UI, sans-serif", color=INK, size=13)


def _layout(fig: go.Figure, height: int = 320, legend: bool = True) -> go.Figure:
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), font=FONT, paper_bgcolor="white",
                      plot_bgcolor="white", showlegend=legend, legend=dict(orientation="h", y=-0.15))
    return fig


def sentiment_pie(positive: float, neutral: float, negative: float) -> go.Figure:
    fig = go.Figure(go.Pie(labels=["Positive", "Neutral", "Negative"], values=[positive, neutral, negative], hole=0.55,
                           marker=dict(colors=[POS, NEU, NEG], line=dict(color="white", width=3)),
                           textinfo="label+percent", sort=False, direction="clockwise",
                           hovertemplate="%{label}: %{value}%<extra></extra>"))
    return _layout(fig, 320, legend=False)


def score_bar(names: list, scores: list) -> go.Figure:
    fig = go.Figure(go.Bar(x=scores, y=names, orientation="h", marker_color=POS, text=scores, textposition="outside",
                           hovertemplate="%{y}: %{x}/100<extra></extra>"))
    fig.update_xaxes(range=[0, 105], gridcolor=GRID, title="Purchase interest score")
    fig.update_yaxes(autorange="reversed")
    return _layout(fig, max(240, 44 * len(names) + 60), legend=False)


def category_bar(categories: dict) -> go.Figure:
    fig = go.Figure(go.Bar(x=list(categories.values()), y=list(categories.keys()), orientation="h",
                           marker_color=NEU, text=list(categories.values()), textposition="outside"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(gridcolor=GRID, title="Analyses")
    return _layout(fig, max(240, 44 * len(categories) + 60), legend=False)


def verdict_bar(verdicts: dict) -> go.Figure:
    order = ["Promising Product", "Needs Improvement", "High Risk"]
    colors = {"Promising Product": "#12805C", "Needs Improvement": "#B26A00", "High Risk": "#C6285B"}
    vals = [verdicts.get(k, 0) for k in order]
    fig = go.Figure(go.Bar(x=order, y=vals, marker_color=[colors[k] for k in order], text=vals,
                           textposition="outside"))
    fig.update_yaxes(gridcolor=GRID, title="Analyses", rangemode="tozero")
    return _layout(fig, 300, legend=False)


def price_curve(points: list, current_price: float) -> go.Figure:
    xs = [p["price"] for p in points]
    ys = [p["intent"] for p in points]
    fig = go.Figure(go.Scatter(x=xs, y=ys, mode="lines+markers", line=dict(color=POS, width=2.5),
                               marker=dict(size=8, color=POS, line=dict(color="white", width=2)),
                               hovertemplate="Rs. %{x:,.0f}: %{y}% would buy<extra></extra>"))
    fig.add_vline(x=current_price, line=dict(color=NEG, dash="dash"), annotation_text="Your price",
                  annotation_position="top")
    fig.update_xaxes(title="Price (Rs.)", gridcolor=GRID)
    fig.update_yaxes(title="Would buy (%)", gridcolor=GRID, rangemode="tozero")
    return _layout(fig, 320, legend=False)


def funnel(steps: list) -> go.Figure:
    fig = go.Figure(go.Funnel(y=[s["step"] for s in steps], x=[s["reached"] for s in steps],
                              marker=dict(color=POS), textinfo="value+percent initial"))
    return _layout(fig, 340, legend=False)


def segment_bar(rows: list, title: str) -> go.Figure:
    fig = go.Figure(go.Bar(x=[r["label"] for r in rows], y=[r["intent"] for r in rows], marker_color=POS,
                           text=[f"{r['intent']:.0f}%" for r in rows], textposition="outside"))
    fig.update_yaxes(title=title, gridcolor=GRID, range=[0, 110])
    return _layout(fig, 300, legend=False)


def compare_bars(chart: dict) -> go.Figure:
    fig = go.Figure([
        go.Bar(name=chart["a_name"], x=chart["labels"], y=chart["a"], marker_color=POS, text=chart["a"],
               textposition="outside"),
        go.Bar(name=chart["b_name"], x=chart["labels"], y=chart["b"], marker_color=NEG, text=chart["b"],
               textposition="outside")])
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Share of customers (%)", gridcolor=GRID, range=[0, 110])
    return _layout(fig, 340)


def objection_bar(rows: list) -> go.Figure:
    fig = go.Figure(go.Bar(x=[r["pct"] for r in rows], y=[r["text"] for r in rows], orientation="h",
                           marker_color=NEG, text=[f"{r['pct']:.0f}%" for r in rows], textposition="outside"))
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title="% of simulated customers", gridcolor=GRID, range=[0, 105])
    return _layout(fig, max(220, 52 * len(rows) + 60), legend=False)


def revenue_curve(points: list, current_price: float) -> go.Figure:
    fig = go.Figure(go.Scatter(x=[p["price"] for p in points], y=[p["revenue_index"] for p in points],
                               mode="lines+markers", line=dict(color=NEU, width=2.5),
                               marker=dict(size=8, color=NEU, line=dict(color="white", width=2)),
                               hovertemplate="Rs. %{x:,.0f}: index %{y:,.0f}<extra></extra>"))
    fig.add_vline(x=current_price, line=dict(color=NEG, dash="dash"), annotation_text="Your price",
                  annotation_position="top")
    fig.update_xaxes(title="Price (Rs.)", gridcolor=GRID)
    fig.update_yaxes(title="Revenue index", gridcolor=GRID, rangemode="tozero")
    return _layout(fig, 320, legend=False)


def status_bar(counts: dict) -> go.Figure:
    order = ["Draft", "In review", "Approved", "Rejected", "Launched"]
    colors = ["#8A94A8", "#B26A00", "#12805C", "#C6285B", POS]
    vals = [counts.get(k, 0) for k in order]
    fig = go.Figure(go.Bar(x=order, y=vals, marker_color=colors, text=vals, textposition="outside"))
    fig.update_yaxes(gridcolor=GRID, title="Reports", rangemode="tozero")
    return _layout(fig, 280, legend=False)


def simple_bar(labels: list, values: list, x_title: str = "", y_title: str = "Count", color: str | None = None) -> go.Figure:
    color = color or POS
    fig = go.Figure(go.Bar(x=labels, y=values, marker_color=color, text=values, textposition="outside"))
    fig.update_xaxes(title=x_title)
    fig.update_yaxes(gridcolor=GRID, title=y_title, rangemode="tozero")
    return _layout(fig, 300, legend=False)


def benchmark_scatter(product: dict, rivals: list) -> go.Figure:
    fig = go.Figure()
    rated = [r for r in rivals if r["rating"]]
    if rated:
        fig.add_trace(go.Scatter(x=[r["price"] for r in rated], y=[r["rating"] for r in rated], mode="markers+text",
                                 text=[r["name"] for r in rated], textposition="top center", name="Competitors",
                                 marker=dict(size=13, color=NEU, line=dict(color="white", width=2))))
    fig.add_trace(go.Scatter(x=[product["price"]], y=[product["rating"]], mode="markers+text", text=[product["name"]],
                             textposition="top center", name="Your product",
                             marker=dict(size=17, color=POS, symbol="diamond", line=dict(color="white", width=2))))
    fig.update_xaxes(title="Price (Rs.)", gridcolor=GRID)
    fig.update_yaxes(title="Rating (1-5)", gridcolor=GRID, range=[1, 5.3])
    return _layout(fig, 380)


def profit_lines(scenarios: dict) -> go.Figure:
    colors = {"Low": NEG, "Base": POS, "High": "#12805C"}
    fig = go.Figure()
    for name, res in scenarios.items():
        fig.add_trace(go.Scatter(x=[r["month"] for r in res["rows"]], y=[r["cumulative_profit"] for r in res["rows"]],
                                 mode="lines+markers", name=name, line=dict(color=colors.get(name, POS), width=2.5),
                                 hovertemplate="Month %{x}: Rs. %{y:,.0f}<extra>" + name + "</extra>"))
    fig.add_hline(y=0, line=dict(color=MUTED, dash="dot"))
    fig.update_xaxes(title="Month", gridcolor=GRID, dtick=1)
    fig.update_yaxes(title="Cumulative profit (Rs.)", gridcolor=GRID)
    return _layout(fig, 340)


def monthly_bars(rows: list) -> go.Figure:
    fig = go.Figure([go.Bar(name="Revenue", x=[r["month"] for r in rows], y=[r["revenue"] for r in rows], marker_color=POS),
                     go.Bar(name="Cost", x=[r["month"] for r in rows], y=[r["cost"] for r in rows], marker_color=NEG)])
    fig.update_layout(barmode="group")
    fig.update_xaxes(title="Month", dtick=1)
    fig.update_yaxes(title="Rs.", gridcolor=GRID)
    return _layout(fig, 320)


OK, WARN = "#16A34A", "#F59E0B"


def ring(score: float, label: str = "", color: str | None = None) -> go.Figure:
    """Circular progress indicator for a 0-100 score."""
    color = color or (OK if score >= 80 else POS if score >= 60 else WARN if score >= 40 else NEG)
    fig = go.Figure(go.Pie(values=[score, max(0, 100 - score)], hole=0.74, sort=False, direction="clockwise",
                           marker=dict(colors=[color, GRID], line=dict(width=0)), textinfo="none", hoverinfo="skip"))
    fig.add_annotation(text=f"<b style='font-size:44px'>{score:.0f}</b><br><span style='font-size:13px;color:{MUTED}'>"
                            f"{label or 'out of 100'}</span>", showarrow=False, x=0.5, y=0.5)
    return _layout(fig, 300, legend=False)


def factor_bars(factors: list) -> go.Figure:
    names = [f["name"] for f in factors]
    fig = go.Figure(go.Bar(x=[f["points"] for f in factors], y=names, orientation="h", marker_color=POS,
                           text=[f"{f['points']:.0f} / {f['weight']}" for f in factors], textposition="outside",
                           hovertemplate="%{y}: %{x} points<extra></extra>"))
    fig.update_xaxes(range=[0, 30], gridcolor=GRID, title="Points")
    fig.update_yaxes(autorange="reversed")
    return _layout(fig, 300, legend=False)


def trend_line(labels: list, values: list, title: str = "Purchase interest score") -> go.Figure:
    fig = go.Figure(go.Scatter(x=labels, y=values, mode="lines+markers", line=dict(color=POS, width=3),
                               marker=dict(size=8, color=NEU), hovertemplate="%{x}: %{y}<extra></extra>"))
    fig.update_yaxes(range=[0, 100], gridcolor=GRID, title=title)
    fig.update_xaxes(showgrid=False)
    return _layout(fig, 300, legend=False)


def grouped_bars(labels: list, series: dict, y_title: str = "") -> go.Figure:
    colors = [POS, NEU, "#9AA6BD", NEG]
    fig = go.Figure([go.Bar(name=n, x=labels, y=v, marker_color=colors[i % 4]) for i, (n, v) in enumerate(series.items())])
    fig.update_layout(barmode="group")
    fig.update_yaxes(gridcolor=GRID, title=y_title)
    return _layout(fig, 340, legend=len(series) > 1)
