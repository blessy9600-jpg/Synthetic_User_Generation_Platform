import pandas as pd
import streamlit as st

from config import Config
from services import benchmark, demo_engine, extras, intel
from utils import charts, insights, ui
from utils.state import pick_report

ui.setup("Competitor Intelligence", "🏁")
ui.header("Competitor Intelligence", "Compare your product with rivals you know about.", "🏁", "Planning")
a = pick_report("ci2_report")
if not a:
    st.stop()

names = [n.strip() for n in (a["competitors"] or "").replace(";", ",").split(",") if n.strip()]
tab_ai, tab_pos = st.tabs(["Competitor comparison", "Price and rating position"])

with tab_ai:
    st.write(f"Your product: **{a['product_name']}** at Rs. {a['price']:,.0f}.")
    st.caption("Enter what you know about each competitor. Their details are your own data. Only the lines tagged "
               "'AI suggestion' are generated, and they are not verified facts about any company.")
    seed = pd.DataFrame({"name": names[:6] or [""], "product": [""] * max(len(names[:6]), 1),
                         "price": [None] * max(len(names[:6]), 1), "features": [""] * max(len(names[:6]), 1),
                         "advantages": [""] * max(len(names[:6]), 1)})
    edited = st.data_editor(seed, num_rows="dynamic", use_container_width=True, key="ci_editor",
                            column_config={"name": "Competitor", "product": "Competitor product",
                                           "price": st.column_config.NumberColumn("Price (Rs.)", min_value=1),
                                           "features": "Features (comma separated)",
                                           "advantages": "Their advantages"})
    if st.button("Compare", type="primary", key="ci_go"):
        try:
            with st.spinner("Comparing…"):
                st.session_state["ci_result"] = intel.competitor_intel(a, edited.to_dict("records"))
                st.session_state["ci_for"] = a["id"]
        except ValueError as exc:
            st.error(str(exc))
    res = st.session_state.get("ci_result")
    if res and st.session_state.get("ci_for") == a["id"]:
        ui.note(res["note"])
        k = st.columns(3)
        with k[0]:
            ui.kpi("Competitors compared", len(res["rivals"]), icon="🏁")
        with k[1]:
            ui.kpi("Average rival price", f"Rs. {res['avg_price']:,.0f}" if res["avg_price"] else "Not given", icon="💰",
                   help="Average of the competitor prices you entered.")
        with k[2]:
            ui.kpi("Features compared", len(res["matrix"]), icon="🧩")
        left, right = st.columns(2)
        with left:
            st.subheader("Product advantages")
            ui.tagged_list(res["advantages"] or [{"text": "No clear advantage found from the details entered.", "source": "ai"}])
        with right:
            st.subheader("Competitor advantages")
            ui.tagged_list(res["competitor_advantages"] or [{"text": "None found from the details entered.", "source": "ai"}])
        if res["pricing"]:
            st.subheader("Pricing differences")
            pr = pd.DataFrame(res["pricing"])
            st.dataframe(pr, use_container_width=True, hide_index=True)
            st.plotly_chart(charts.grouped_bars(list(pr["Competitor"]), {"Their price": list(pr["Their price"]),
                                                                          "Your price": list(pr["Your price"])}, "Rs."),
                            use_container_width=True)
        if res["matrix"]:
            st.subheader("Feature comparison")
            m = pd.DataFrame(res["matrix"]).set_index("Feature").replace({True: "✅", False: "—"})
            st.dataframe(m, use_container_width=True)
        left, right = st.columns(2)
        with left:
            st.subheader("Differentiation opportunities")
            ui.tagged_list(res["opportunities"])
        with right:
            st.subheader("Recommendations")
            ui.tagged_list(res["recommendations"])
        if st.button("Save to this report's PDF", key="ci_save"):
            extras.save(Config.DATABASE, a["id"], "competitors", {k_: res[k_] for k_ in
                        ("pricing", "advantages", "competitor_advantages", "opportunities", "recommendations", "avg_price")})
            st.success("Saved. The next PDF for this report will include the competitor analysis.")

with tab_pos:
    sim_rating = float(a["result"].get("simulation", {}).get("avg_rating") or
                       demo_engine.evidence(demo_engine.simulate(insights.product_data(a)))["avg_rating"])
    st.write(f"Your product: **{a['product_name']}** at Rs. {a['price']:,.0f}, simulated rating **{sim_rating:.1f} / 5**.")
    st.caption("Enter each competitor's real price and, if you know it, its rating from a store or review site. "
               "Those two columns are your own data, not simulated.")
    seed_rows = pd.DataFrame({"name": names or [""], "price": [None] * max(len(names), 1),
                              "rating": [None] * max(len(names), 1)})
    edited2 = st.data_editor(seed_rows, num_rows="dynamic", use_container_width=True, key="cb_editor",
                             column_config={"name": "Competitor", "price": st.column_config.NumberColumn("Price (Rs.)", min_value=1),
                                            "rating": st.column_config.NumberColumn("Rating (1-5)", min_value=1, max_value=5)})
    try:
        pos = benchmark.position(float(a["price"]), sim_rating, edited2.to_dict("records"))
    except ValueError as exc:
        st.info(str(exc))
    else:
        k = st.columns(3)
        with k[0]:
            ui.kpi("Price position", pos["price_tag"], icon="🏷️")
        with k[1]:
            ui.kpi("Market position", pos["quadrant"], icon="📍")
        with k[2]:
            ui.kpi("Gap to average price", f"{pos['price_gap_pct']:+.0f}", "%", icon="↔️")
        ui.bullets(pos["notes"])
        st.plotly_chart(charts.benchmark_scatter({"name": a["product_name"], "price": float(a["price"]), "rating": sim_rating},
                                                 pos["rivals"]), use_container_width=True)
        ui.note("Your product's rating is simulated; the competitor figures are what you entered.")
