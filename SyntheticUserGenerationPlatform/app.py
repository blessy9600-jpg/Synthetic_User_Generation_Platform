"""SYNTHETIC USER GENERATION PLATFORM - home page.  Run with:  streamlit run app.py"""
from html import escape

import streamlit as st

from config import Config
from services import accounts, demo_engine
from utils import auth, ui
from utils.state import get_ai, get_db

EXAMPLE = {"name": "StudyBuddy AI Tutor", "category": "Education & Learning",
           "description": "Mobile app that explains topics step by step and creates practice quizzes",
           "target_audience": "College students aged 18-24", "price": 299.0,
           "features": "Doubt solving, daily quizzes, progress tracking", "usp": "Explains answers in simple English",
           "competitors": "Byju's, Unacademy"}


@st.cache_resource(show_spinner=False)
def live_example() -> dict:
    """The example product analysed by the real simulation engine (cached, repeatable)."""
    result, _ = demo_engine.analyse(EXAMPLE)
    return result


def demo_card() -> str:
    try:
        r = live_example()
    except Exception:  # noqa: BLE001 - the home page must always load
        return ""
    s, pi, v = r["sentiment"], r["purchase_interest"], r["recommendation"]["verdict"]
    cls = ui.VERDICT_CLASS.get(v, "pp-warn")
    return (f'<div class="pp-demo"><div class="lab">LIVE EXAMPLE · {escape(EXAMPLE["name"])}</div>'
            f'<div class="big">{pi["score"]}<span style="font-size:1rem;color:var(--muted)"> / 100</span></div>'
            f'<div class="lab">Purchase interest · {escape(pi["level"])}</div>'
            f'<div class="pp-bar"><i style="width:{s["positive"]}%;background:var(--accent)"></i>'
            f'<i style="width:{s["neutral"]}%;background:var(--accent2)"></i><i style="width:{s["negative"]}%;background:#E0457B"></i></div>'
            f'<div class="lab">{s["positive"]}% positive · {s["neutral"]}% neutral · {s["negative"]}% negative</div>'
            f'<div style="margin-top:10px"><span class="pp-badge {cls}" style="font-size:.85rem">{escape(v)}</span></div>'
            f'<div class="lab" style="margin-top:10px;font-weight:500">Calculated just now by the simulation engine from 150 '
            f'fictional customers. Not real survey data.</div></div>')


user = ui.setup("Home")
ui.hero("Know Your Market Before You Launch.",
        "Test a product idea on 150 simulated customers, see who would buy and why, set the right price, and "
        "get a launch-ready report. Before you spend a rupee on the real thing.",
        tag="Understand the Market. Predict the Future. Launch with Confidence.", side_html=demo_card())

can_create = accounts.can(auth.role(), "create")
b1, b2, b3, _ = st.columns([1, 1, 1, 2])
with b1:
    if can_create:
        st.page_link("pages/2_Product_Analysis.py", label="Start Analysis", icon="🚀")
with b2:
    st.page_link("pages/1_Dashboard.py", label="Explore Dashboard", icon="📊")
with b3:
    st.page_link("pages/16_Analysis_History.py", label="Reports and decisions", icon="🗂️")
st.write("")

stats = get_db().stats()
k = st.columns(4)
with k[0]:
    ui.kpi("Products analysed", stats["total"], icon="📦", help="Every analysis saved in this workspace.")
with k[1]:
    ui.kpi("Average purchase interest", stats["avg_score"], " / 100", icon="🎯",
           help="Average simulated purchase interest score across saved analyses.")
with k[2]:
    ui.kpi("Average positive sentiment", stats["avg_positive"], "%", icon="💬",
           help="Share of simulated customers who reacted positively, averaged over saved analyses.")
with k[3]:
    ui.kpi("Promising products", stats["verdicts"].get("Promising Product", 0), icon="🌟",
           help="Products whose final recommendation is Promising Product.")

st.subheader("Everything you need before a launch")
features = [
    ("🎯", "Product analysis", "Sentiment, purchase interest, five personas, strengths, risks and a clear verdict."),
    ("🧭", "AI Market Readiness Score", "One score from 0 to 100 built from six factors, with strengths, weaknesses and fixes."),
    ("👥", "Persona generator", "Fictional customer profiles with expectations, concerns and likely feedback."),
    ("🏁", "Competitor intelligence", "Compare features and prices, with your input clearly separated from AI suggestions."),
    ("💰", "Smart pricing", "Cost, margin, price sensitivity and pricing scenarios on charts."),
    ("🧩", "SWOT analysis", "Four clear cards you can download."),
    ("🤖", "AI improvement assistant", "Ask how to improve, add features or reach students. Answers use your analysis."),
    ("🚀", "Launch simulator", "Compare launch plans by price, audience, features and marketing strategy."),
]
for row in range(0, len(features), 4):
    cols = st.columns(4)
    for col, (ic, title, text) in zip(cols, features[row:row + 4]):
        with col:
            ui.card(title, text, ic)
            st.write("")

st.subheader("How it works")
steps = st.columns(4)
flow = [("1", "Describe your product", "Enter the details, or upload a CSV of up to 25 products."),
        ("2", "Simulate customers", "150 fictional customers react using their budgets, habits and attitudes."
         + (" Gemini writes the analysis." if get_ai().live else " Demo mode works without an API key.")),
        ("3", "Plan the launch", "Check readiness, optimise the price, compare rivals and test launch plans."),
        ("4", "Decide and report", "Record the decision, add review notes and download a PDF report.")]
for col, (n, title, text) in zip(steps, flow):
    with col:
        ui.card(f"Step {n}: {title}", text)

st.subheader("Why this platform")
why = st.columns(3)
with why[0]:
    ui.card("Honest by design", "Every figure is calculated from the simulation. Nothing is random or hard-coded, and every page says the customers are fictional.", "🔍")
with why[1]:
    ui.card("Built for teams", "Roles, a review workflow, an activity log and backups, so decisions are on record.", "🛡️")
with why[2]:
    ui.card("Works without an API key", "Demo mode uses the Synthetic User Platform. Add a Gemini key for richer written analysis.", "⚡")

st.subheader("Technology")
ui.chips(["Python", "Streamlit", "Plotly", "Pandas", "SQLite", "ReportLab PDF", "Google Gemini (optional)",
          "Synthetic User Platform · Modules 1–10"])
ui.note()
ui.footer()
