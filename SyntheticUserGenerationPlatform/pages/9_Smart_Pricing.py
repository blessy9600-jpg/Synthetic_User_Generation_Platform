import pandas as pd
import streamlit as st

from config import CATEGORIES, Config
from services import extras, intel
from utils import charts, insights, ui
from utils.state import pick_report, run_analysis

ui.setup("Smart Pricing", "💰")
ui.header("Smart Pricing Insights", "Is the price right? Cost, margin, price sensitivity and pricing scenarios.", "💰", "Planning")
a = pick_report("po_report")
if not a:
    st.stop()

tab_smart, tab_curve = st.tabs(["Pricing insights", "Price curve and optimizer"])

with tab_smart:
    with st.form("pricing_form"):
        c1, c2 = st.columns(2)
        price = c1.number_input("Current product price (Rs.)", min_value=1, value=int(a["price"]), step=100, key="sp_price")
        cost = c2.number_input("Estimated production cost per unit (Rs.)", min_value=0, value=0, step=50, key="sp_cost",
                               help="What it costs you to make or buy and deliver one unit.")
        c3, c4 = st.columns(2)
        audience = c3.text_input("Target audience", value=a["target_audience"], max_chars=300, key="sp_aud")
        category = c4.selectbox("Product category", CATEGORIES, key="sp_cat",
                                index=CATEGORIES.index(a["category"]) if a["category"] in CATEGORIES else 0)
        comp = st.text_input("Competitor prices in Rs., if you know them (comma separated)", max_chars=200, key="sp_comp",
                             placeholder="e.g. 3999, 5500")
        go = st.form_submit_button("Analyse pricing", type="primary")
    if go:
        try:
            prices = [float(x) for x in comp.replace(";", ",").split(",") if x.strip()]
        except ValueError:
            st.error("Competitor prices must be numbers, for example: 3999, 5500.")
            prices = None
        if prices is not None:
            if cost <= 0:
                st.error("Enter your production cost per unit so the margin can be worked out.")
            else:
                try:
                    with st.spinner("Testing prices on the simulated customers…"):
                        st.session_state["sp_result"] = intel.pricing_insights(a, float(price), float(cost), audience.strip(),
                                                                               category, prices)
                        st.session_state["sp_for"] = a["id"]
                except ValueError as exc:
                    st.error(str(exc))
    res = st.session_state.get("sp_result")
    if res and st.session_state.get("sp_for") == a["id"]:
        ui.note(res["note"])
        tone = {"Well suited": "pp-ok", "Acceptable, with room to improve": "pp-info"}.get(res["suitability"], "pp-warn")
        st.markdown("**Pricing suitability**")
        ui.badge(res["suitability"], tone)
        st.write("")
        k = st.columns(4)
        with k[0]:
            ui.kpi("Margin per unit", f"Rs. {res['margin']:,.0f}", icon="💵", sub=f"{res['margin_pct']:.0f}% of the price",
                   help="Selling price minus production cost.")
        with k[1]:
            ui.kpi("Price sensitivity", res["sensitivity"], icon="📉",
                   sub=f"{res['drop_per_10pct']:.0f} pts lost per +10% price",
                   help="How many points of purchase intent customers lose when the price rises 10%.")
        with k[2]:
            ui.kpi("Would buy at this price", f"{res['now']['intent']:.0f}", "%", icon="🛒")
        with k[3]:
            ui.kpi("Best profit price", f"Rs. {res['best_profit']['price']:,}", icon="🏆",
                   sub=f"{res['best_profit']['intent']:.0f}% would buy", help="Highest simulated (price - cost) x buyers.")
        st.subheader("Cost and selling price")
        st.plotly_chart(charts.simple_bar(["Production cost", "Selling price", "Margin"],
                                          [res["cost"], res["price"], max(res["margin"], 0)], "", "Rs. per unit"),
                        use_container_width=True)
        st.subheader("Suggested pricing scenarios")
        sc = res["scenarios"]
        labels = [f"{s['scenario']}<br>Rs. {s['price']:,}" for s in sc]
        left, right = st.columns(2)
        with left:
            st.markdown("**Would buy (%)**")
            st.plotly_chart(charts.simple_bar(labels, [s["intent"] for s in sc], "", "Would buy (%)"), use_container_width=True)
        with right:
            st.markdown("**Profit index (margin × buyers)**")
            st.plotly_chart(charts.simple_bar(labels, [s["profit_index"] for s in sc], "", "Profit index"),
                            use_container_width=True)
        st.dataframe(pd.DataFrame([{"Scenario": s["scenario"], "Price (Rs.)": s["price"], "Would buy (%)": s["intent"],
                                    "Buyers": s["buyers"], "Margin (Rs.)": s["margin"], "Margin %": s["margin_pct"],
                                    "Profit index": s["profit_index"]} for s in sc]),
                     use_container_width=True, hide_index=True)
        left, right = st.columns(2)
        with left:
            st.subheader("Pricing risks")
            ui.bullets(res["risks"])
        with right:
            st.subheader("Recommendations")
            ui.bullets(res["recommendations"])
        if st.button("Save to this report's PDF", key="sp_save"):
            extras.save(Config.DATABASE, a["id"], "pricing", {k_: res[k_] for k_ in
                        ("price", "cost", "margin", "margin_pct", "suitability", "sensitivity", "drop_per_10pct", "scenarios",
                         "risks", "recommendations")})
            st.success("Saved. The next PDF for this report will include the pricing insights.")

with tab_curve:
    low, high = st.slider("Price range as a share of your price", 0.2, 3.0, (0.4, 2.0), 0.1, key="po_range")
    res2 = insights.optimise_price(a, insights.price_grid(float(a["price"]), low, high))
    rows, now = res2["rows"], res2["current"]
    k = st.columns(3)
    with k[0]:
        ui.kpi("Your price", f"Rs. {a['price']:,.0f}", f"  ({now['intent']:.0f}% would buy)", icon="🏷️")
    with k[1]:
        ui.kpi("Best for sales", f"Rs. {res2['best_intent']['price']:,}", f"  ({res2['best_intent']['intent']:.0f}% would buy)", icon="🛒")
    with k[2]:
        ui.kpi("Best for revenue", f"Rs. {res2['best_revenue']['price']:,}", f"  ({res2['best_revenue']['intent']:.0f}% would buy)", icon="💰")
    st.write("")
    left, right = st.columns(2)
    with left:
        st.markdown("**Would buy (%) at each price**")
        st.plotly_chart(charts.price_curve(rows, float(a["price"])), use_container_width=True)
    with right:
        st.markdown("**Revenue index (price × buyers)**")
        st.plotly_chart(charts.revenue_curve(rows, float(a["price"])), use_container_width=True)
    st.dataframe(pd.DataFrame(rows).rename(columns={"price": "Price (Rs.)", "intent": "Would buy (%)", "buyers": "Buyers",
                                                    "revenue_index": "Revenue index", "avg_rating": "Average rating"}),
                 use_container_width=True, hide_index=True)
    ui.note("The revenue index ignores costs and profit, and the customers are simulated. Treat the best price as a "
            "starting point to test, not a final answer.")
    st.subheader("Try a price")
    price_try = st.number_input("Price to try (Rs.)", min_value=1, value=int(res2["best_revenue"]["price"]), step=100, key="po_try")
    if st.button("Save this price as a new analysis", type="primary"):
        data = insights.product_data(a)
        data["price"] = float(price_try)
        try:
            with st.spinner("Analysing at the new price…"):
                run_analysis(data)
            st.success("Saved. Open Customer Insights or Report Download to see it.")
        except PermissionError as exc:
            st.error(str(exc))
        except Exception as exc:  # noqa: BLE001
            st.error(f"Could not save ({type(exc).__name__}).")
