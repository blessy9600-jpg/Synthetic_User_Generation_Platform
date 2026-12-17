import pandas as pd
import streamlit as st

from services import intel
from utils import charts, ui
from utils.state import pick_report

ui.setup("Launch Simulator", "🚀")
ui.header("Product Launch Simulator", "Compare launch plans by price, audience, features and marketing strategy.", "🚀", "Planning")
a = pick_report("ls_report")
if not a:
    st.stop()

ui.note("These are hypothetical scenarios from simulated customers. They are not real-world forecasts.")
strategies = list(intel.STRATEGIES)
with st.form("launch_form"):
    cols = st.columns(3)
    specs = []
    for i, col in enumerate(cols):
        with col:
            st.markdown(f"**Scenario {'ABC'[i]}**")
            on = True if i == 0 else st.checkbox("Include", value=(i == 1), key=f"ls_on{i}")
            name = st.text_input("Name", value=["Current plan", "Lower price", "New audience"][i], max_chars=40, key=f"ls_name{i}")
            price = st.number_input("Price (Rs.)", min_value=1, value=int(a["price"] * (1, 0.85, 1)[i]), step=100, key=f"ls_price{i}")
            disc = st.slider("Launch discount (%)", 0, 40, 0, key=f"ls_disc{i}")
            aud = st.text_input("Target audience", value=a["target_audience"], max_chars=300, key=f"ls_aud{i}")
            feat = st.text_area("Features", value=a["features"], height=70, max_chars=600, key=f"ls_feat{i}")
            strat = st.selectbox("Marketing strategy", strategies, index=i % len(strategies), key=f"ls_strat{i}")
            specs.append((on, {"name": name, "price": price, "discount_pct": disc, "audience": aud, "features": feat,
                               "strategy": strat}))
    go = st.form_submit_button("Simulate launch scenarios", type="primary")

if go:
    chosen = [s for on, s in specs if on]
    with st.spinner("Running each scenario on simulated customers…"):
        st.session_state["ls_result"] = intel.launch_scenarios(a, chosen)
        st.session_state["ls_for"] = a["id"]

res = st.session_state.get("ls_result")
if res and st.session_state.get("ls_for") == a["id"]:
    best = max(res, key=lambda s: (s["score"], s["intent"]))
    st.success(f"Highest simulated customer interest: **{best['name']}** (score {best['score']} / 100). "
               "This is a hypothetical comparison.")
    names = [s["name"] for s in res]
    left, right = st.columns(2)
    with left:
        st.markdown("**Purchase interest score**")
        st.plotly_chart(charts.simple_bar(names, [s["score"] for s in res], "", "Score / 100"), use_container_width=True)
    with right:
        st.markdown("**Interested customers per 1,000 people reached**")
        st.plotly_chart(charts.simple_bar(names, [s["interested_per_1000"] for s in res], "", "Customers"),
                        use_container_width=True)
    cols = st.columns(len(res))
    for col, s in zip(cols, res):
        with col:
            with st.container(border=True):
                st.markdown(f"### {s['name']}")
                ui.badge(s["verdict"])
                st.markdown(f"**Expected customer interest:** {s['level']} ({s['score']} / 100, {s['intent']:.0f}% would buy)")
                st.caption(f"Price Rs. {s['price']:,.0f}" + (f" after a {s['discount_pct']:.0f}% launch discount" if s["discount_pct"] else "")
                           + f" · {s['strategy']} ({s['strategy_fit']}, cost: {s['strategy_cost']})")
                st.markdown("**Potential advantages**")
                ui.bullets(s["advantages"])
                st.markdown("**Potential risks**")
                ui.bullets(s["risks"] or ["No strong risk found."])
                st.markdown("**Suggested strategy**")
                st.write(s["suggestion"])
                st.caption(s["strategy_note"])
    st.dataframe(pd.DataFrame([{"Scenario": s["name"], "Price (Rs.)": s["price"], "Score": s["score"], "Would buy (%)": s["intent"],
                                "Positive (%)": s["positive"], "Negative (%)": s["negative"], "Verdict": s["verdict"],
                                "Strategy fit": s["strategy_fit"]} for s in res]),
                 use_container_width=True, hide_index=True)
    ui.note("Marketing strategy does not change the simulated purchase interest. It shows how well the channel suits the audience. "
            "Price, audience and features do change the simulation.")
