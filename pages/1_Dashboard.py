from datetime import date

import pandas as pd
import streamlit as st

from config import Config
from services import workflow
from utils import charts, ui
from utils.state import get_db

ui.setup("Dashboard", "📊")
ui.header("Dashboard", "Portfolio overview of every analysis your team has run.", "📊", "Overview")

rows = get_db().list(limit=500)
if not rows:
    st.info("No analyses yet. Your results will appear here after your first analysis.")
    st.page_link("pages/2_Product_Analysis.py", label="Analyze a product", icon="🚀")
    st.stop()

df = pd.DataFrame(rows)
df["when"] = pd.to_datetime(df["created_at"], errors="coerce")
df["day"] = df["when"].dt.date

# ------------------------------------------------------------------ filters
with st.container(border=True):
    f1, f2, f3 = st.columns([2, 2, 2])
    cats = sorted(df["category"].unique())
    chosen = f1.multiselect("Product category", cats, key="dash_cat", placeholder="All categories")
    name = f2.text_input("Product name", key="dash_name", placeholder="Search by name", max_chars=80)
    lo, hi = df["day"].min(), df["day"].max()
    picked = f3.date_input("Analysis date", value=(lo, hi), min_value=lo, max_value=max(hi, date.today()), key="dash_dates")
    start, end = (picked[0], picked[-1]) if isinstance(picked, (list, tuple)) and picked else (picked or lo, picked or hi)

view = df[(df["day"] >= start) & (df["day"] <= end)]
if chosen:
    view = view[view["category"].isin(chosen)]
if name.strip():
    view = view[view["product_name"].str.contains(name.strip(), case=False, regex=False)]
if view.empty:
    st.warning("No analyses match these filters. Widen the date range or clear the other filters.")
    st.stop()
view = view.sort_values("when", ascending=False)


def trend(col: str):
    """Newer half minus older half, only when there are at least 4 analyses to compare."""
    if len(view) < 4:
        return None
    half = len(view) // 2
    return round(float(view[col].iloc[:half].mean() - view[col].iloc[-half:].mean()), 1)


total = len(view)
promising = int((view["verdict"] == "Promising Product").sum())
needs = int((view["verdict"] != "Promising Product").sum())
k = st.columns(5)
with k[0]:
    ui.kpi("Total products analysed", total, icon="📦", sub=f"{view['category'].nunique()} categories",
           help="Number of saved analyses that match the filters.")
with k[1]:
    ui.kpi("Average purchase interest", round(view["purchase_score"].mean()), " / 100", icon="🎯",
           trend=trend("purchase_score"), sub="vs older analyses" if trend("purchase_score") is not None else "",
           help="Average simulated purchase interest score (0-100).")
with k[2]:
    ui.kpi("Positive customer sentiment", round(view["positive"].mean()), "%", icon="💬",
           trend=trend("positive"), sub="vs older analyses" if trend("positive") is not None else "",
           help="Average share of simulated customers who reacted positively.")
with k[3]:
    ui.kpi("High potential products", promising, icon="🌟", sub="verdict: Promising Product",
           help="Products whose final recommendation is Promising Product.")
with k[4]:
    ui.kpi("Requiring improvement", needs, icon="🛠️", sub="Needs Improvement or High Risk",
           help="Products rated Needs Improvement or High Risk.", good_when_up=False)
st.write("")

left, right = st.columns(2)
with left:
    st.subheader("Customer sentiment distribution")
    st.plotly_chart(charts.sentiment_pie(round(view["positive"].mean()), round(view["neutral"].mean()),
                                         round(view["negative"].mean())), use_container_width=True)
with right:
    st.subheader("Purchase interest analysis")
    lv = view["interest_level"].value_counts()
    order = [x for x in ("High", "Medium", "Low") if x in lv.index]
    st.plotly_chart(charts.simple_bar(order, [int(lv[x]) for x in order], "Interest level", "Products"),
                    use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Product category distribution")
    cc = view["category"].value_counts()
    st.plotly_chart(charts.category_bar({c: int(n) for c, n in cc.items()}), use_container_width=True)
with right:
    st.subheader("Product performance comparison")
    top = view.sort_values("purchase_score", ascending=False).head(8)
    st.plotly_chart(charts.score_bar(list(top["product_name"]), [int(x) for x in top["purchase_score"]]),
                    use_container_width=True)

st.subheader("Historical analysis trend")
if total >= 2:
    ordered = view.sort_values("when")
    st.plotly_chart(charts.trend_line([w.strftime("%d %b %H:%M") for w in ordered["when"]],
                                      [int(x) for x in ordered["purchase_score"]]), use_container_width=True)
else:
    st.info("Run at least two analyses to see a trend over time.")

left, right = st.columns(2)
with left:
    st.subheader("Verdicts")
    st.plotly_chart(charts.verdict_bar({v: int(n) for v, n in view["verdict"].value_counts().items()}),
                    use_container_width=True)
with right:
    st.subheader("Decision pipeline")
    counts, shown = {}, set(view["id"])
    for rid, status in workflow.statuses(Config.DATABASE).items():
        if rid in shown:
            counts[status] = counts.get(status, 0) + 1
    st.plotly_chart(charts.status_bar(counts), use_container_width=True)

st.subheader("Recent analyses")
out = view.head(10)
st.dataframe(pd.DataFrame({"Product": out["product_name"], "Category": out["category"], "Price (Rs.)": out["price"],
                           "Score": out["purchase_score"], "Level": out["interest_level"], "Verdict": out["verdict"],
                           "Date": out["created_at"].str[:16].str.replace("T", " ")}),
             use_container_width=True, hide_index=True)
ui.note()
