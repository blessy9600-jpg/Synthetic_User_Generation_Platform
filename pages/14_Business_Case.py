import pandas as pd
import streamlit as st

from services import business
from utils import charts, ui
from utils.state import pick_report

ui.setup("Business Case", "💼")
ui.header("Business Case", "Turn the simulated interest into a revenue, profit and break-even forecast.", "💼", "Planning")
a = pick_report("bc_report")
if not a:
    st.stop()
sim = a["result"].get("simulation") or {}
intent = float(sim.get("purchase_intent") or a["result"]["sentiment"]["positive"])

st.write(f"**{a['product_name']}** · price Rs. {a['price']:,.0f} · simulated purchase intent **{intent:.0f}%**")
st.caption("Everything below depends on the assumptions you enter. Stated interest is not real sales, so the model "
           "applies a conversion factor and shows Low, Base and High scenarios.")

with st.form("bc_form"):
    c1, c2, c3 = st.columns(3)
    market = c1.number_input("Target market size (customers)", min_value=0, value=200_000, step=10_000)
    reach = c2.number_input("Share you can reach (%)", min_value=0.0, max_value=100.0, value=5.0, step=0.5)
    conv = c3.number_input("Intent-to-purchase conversion (%)", min_value=0.0, max_value=100.0, value=30.0, step=5.0,
                           help="Only some people who say they would buy actually buy. 20-40% is a common starting point.")
    c4, c5, c6 = st.columns(3)
    cost = c4.number_input("Cost per unit (Rs.)", min_value=0.0, value=float(round(a["price"] * 0.5)), step=50.0)
    fixed = c5.number_input("Fixed launch cost (Rs.)", min_value=0.0, value=500_000.0, step=50_000.0)
    marketing = c6.number_input("Monthly marketing (Rs.)", min_value=0.0, value=50_000.0, step=5_000.0)
    c7, c8 = st.columns(2)
    months = c7.slider("Months to forecast", 3, 36, 12)
    ramp = c8.slider("Months to reach full sales", 1, 12, 3)
    go = st.form_submit_button("Calculate", type="primary")

if go or st.session_state.get("bc_done"):
    st.session_state["bc_done"] = True
    try:
        sc = business.all_scenarios(intent_pct=intent, price=float(a["price"]), market_size=int(market),
                                    reach_pct=float(reach), conversion_pct=float(conv), unit_cost=float(cost),
                                    fixed_cost=float(fixed), months=int(months), ramp_months=int(ramp),
                                    monthly_marketing=float(marketing))
    except ValueError as exc:
        st.error(str(exc))
        st.stop()
    base = sc["Base"]["summary"]
    k = st.columns(4)
    with k[0]:
        ui.kpi("Base revenue", f"Rs. {base['revenue']:,}")
    with k[1]:
        ui.kpi("Base profit", f"Rs. {base['profit']:,}")
    with k[2]:
        ui.kpi("Break-even month", base["break_even_month"] or "Not reached")
    with k[3]:
        ui.kpi("Unit margin", f"{base['margin_pct']}", "%")
    if base["unit_margin"] <= 0:
        st.error("The cost per unit is at or above the price, so each sale loses money.")
    st.subheader("Scenarios")
    st.dataframe(pd.DataFrame([{"Scenario": n, "Units sold": r["summary"]["units"], "Revenue (Rs.)": r["summary"]["revenue"],
                                "Profit (Rs.)": r["summary"]["profit"],
                                "Break-even month": r["summary"]["break_even_month"] or "Not reached"}
                               for n, r in sc.items()]), use_container_width=True, hide_index=True)
    l, r_ = st.columns(2)
    with l:
        st.markdown("**Cumulative profit**")
        st.plotly_chart(charts.profit_lines(sc), use_container_width=True)
    with r_:
        st.markdown("**Base case: revenue and cost per month**")
        st.plotly_chart(charts.monthly_bars(sc["Base"]["rows"]), use_container_width=True)
    table = pd.DataFrame(sc["Base"]["rows"])
    with st.expander("Monthly table (Base case)"):
        st.dataframe(table, use_container_width=True, hide_index=True)
    st.download_button("Download Base forecast as CSV", ("﻿" + table.to_csv(index=False)).encode("utf-8"),
                       f"SyntheticUsers_business_case_{a['id']}.csv", "text/csv")
    ui.note("A forecast built on assumptions and simulated interest. Check every input against your own data before "
            "using it for a decision.")
