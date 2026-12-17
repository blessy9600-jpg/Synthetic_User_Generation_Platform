import streamlit as st

from utils import charts, ui
from utils.state import pick_report

ui.setup("Product Insights", "💡")
ui.header("Product Insights", "Strengths, risks, improvements and the evidence behind the score.", "💡", "Analysis")
a = pick_report("pi_report")
if not a:
    st.stop()
r = a["result"]
ui.note(r["disclaimer"])

st.subheader("Final prediction")
ui.badge(r["recommendation"]["verdict"])
st.write("")
st.write(r["recommendation"]["explanation"])

c1, c2, c3 = st.columns(3)
with c1:
    st.subheader("Strengths")
    ui.bullets(r["strengths"])
with c2:
    st.subheader("Potential problems")
    ui.bullets(r["problems"])
with c3:
    st.subheader("Improvements")
    ui.bullets(r["improvements"])

st.subheader(f"Market opportunity: {r['market_opportunity']['level']}")
st.write(r["market_opportunity"]["assessment"])

sim = r.get("simulation")
if sim:
    st.divider()
    st.subheader("Simulation evidence")
    st.caption(f"{sim['label']} {sim.get('audience_note', '')}")
    k = st.columns(4)
    with k[0]:
        ui.kpi("Customers simulated", sim["n"])
    with k[1]:
        ui.kpi("Simulated purchase intent", f"{sim['purchase_intent']:.0f}", "%")
    with k[2]:
        ui.kpi("Average rating", f"{sim['avg_rating']:.1f}", " / 5")
    with k[3]:
        ui.kpi("Best revenue price", f"Rs. {sim['best_revenue_price']:,}")
    left, right = st.columns(2)
    with left:
        st.markdown("**Purchase intent by price**")
        st.plotly_chart(charts.price_curve(sim["price_curve"], a["price"]), use_container_width=True)
    with right:
        st.markdown("**Shopping journey funnel**")
        st.plotly_chart(charts.funnel(sim["funnel"]), use_container_width=True)
        if sim.get("drop_step"):
            st.caption(f"Most customers who leave do so at: {sim['drop_step']}.")
    left, right = st.columns(2)
    with left:
        st.markdown("**Purchase intent by occupation**")
        st.plotly_chart(charts.segment_bar(sim["segments"]["occupation"], "Would buy (%)"), use_container_width=True)
    with right:
        if sim.get("objections"):
            st.markdown("**Main objections**")
            st.plotly_chart(charts.objection_bar(sim["objections"]), use_container_width=True)
    with st.expander("Price test table"):
        st.dataframe(sim["price_curve"], use_container_width=True, hide_index=True)

with st.expander("Product details you entered"):
    st.write(f"**Description:** {a['description']}")
    st.write(f"**Target audience:** {a['target_audience']}")
    st.write(f"**Features:** {a['features'] or 'Not provided'}")
    st.write(f"**Unique selling point:** {a['usp'] or 'Not provided'}")
    st.write(f"**Competitors:** {a['competitors'] or 'Not provided'}")
