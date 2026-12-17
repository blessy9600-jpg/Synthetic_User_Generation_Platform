import streamlit as st

from services import intel
from utils import charts, insights, ui
from utils.state import pick_report

ui.setup("Market Readiness", "🧭")
ui.header("AI Market Readiness Score", "One score from 0 to 100 for how ready this product is for the market.",
          "🧭", "Planning")
a = pick_report("mr_report")
if not a:
    st.stop()

rd = intel.market_readiness(a)
ui.note(rd["note"])
tone = {"Strong Market Potential": "pp-ok", "Promising with Improvements": "pp-info",
        "Needs Further Validation": "pp-warn", "High Market Risk": "pp-bad"}[rd["category"]]

left, right = st.columns([1, 1.2])
with left:
    st.plotly_chart(charts.ring(rd["score"], "Market readiness"), use_container_width=True)
    ui.badge(rd["category"], tone)
    if rd["capped"]:
        st.caption(f"The raw score would rank higher, but the final recommendation is '{rd['verdict']}', "
                   "so the category is held at this level.")
with right:
    st.subheader("How the score is built")
    st.plotly_chart(charts.factor_bars(rd["factors"]), use_container_width=True)

st.caption("Bands: 80-100 Strong Market Potential · 60-79 Promising with Improvements · "
           "40-59 Needs Further Validation · 0-39 High Market Risk.")

c1, c2, c3 = st.columns(3)
with c1:
    st.subheader("Strengths")
    ui.bullets(rd["strengths"])
with c2:
    st.subheader("Weaknesses")
    ui.bullets(rd["weaknesses"])
with c3:
    st.subheader("Improvement suggestions")
    ui.bullets(rd["improvements"])

with st.expander("See each factor in detail"):
    for f in rd["factors"]:
        st.markdown(f"**{f['name']}** ({f['points']:.1f} / {f['weight']}): {f['detail']}")

st.divider()
st.subheader("Launch checklist")
chk = insights.readiness(a)
ICON = {"pass": "✅", "partial": "🟡", "fail": "❌"}
st.caption(f"Checklist score {chk['score']} / 100 · {chk['verdict']}")
for c in chk["checks"]:
    st.markdown(f"{ICON[c['status']]} **{c['name']}** ({c['points']:.0f} / {c['max']}): {c['detail']}")

st.subheader("Action plan")
for when, items in insights.action_plan(a):
    with st.container(border=True):
        st.markdown(f"**{when}**")
        ui.bullets(items)
