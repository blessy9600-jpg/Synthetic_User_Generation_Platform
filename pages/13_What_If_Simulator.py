import streamlit as st

from utils import charts, insights, ui
from utils.state import pick_report, run_analysis

ui.setup("What-If Simulator", "🎛️")
ui.header("What-If Simulator", "Change an assumption and compare before saving anything.", "🎛️", "Planning")
a = pick_report("wi_report")
if not a:
    st.stop()

with st.form("whatif"):
    c1, c2 = st.columns(2)
    price = c1.number_input("Price (Rs.)", min_value=1, value=int(a["price"]), step=100)
    audience = c2.text_input("Target audience", value=a["target_audience"], max_chars=300)
    features = st.text_area("Main features", value=a["features"], height=80, max_chars=1000)
    usp = st.text_input("Unique selling point", value=a["usp"], max_chars=400)
    description = st.text_area("Description", value=a["description"], height=80, max_chars=2000)
    go = st.form_submit_button("Run what-if", type="primary")

if go:
    st.session_state["wi_result"] = insights.what_if(a, {"price": float(price), "target_audience": audience.strip(),
                                                         "features": features.strip(), "usp": usp.strip(),
                                                         "description": description.strip()})
    st.session_state["wi_for"] = a["id"]

res = st.session_state.get("wi_result")
if res and st.session_state.get("wi_for") == a["id"]:
    b, n, d = res["base"], res["new"], res["delta"]
    st.caption("Both sides use the demo engine so they are compared like for like.")
    k = st.columns(3)
    with k[0]:
        ui.kpi("Purchase interest", f"{b['score']} → {n['score']}", f"  ({d['score']:+d})")
    with k[1]:
        ui.kpi("Positive sentiment", f"{b['positive']}% → {n['positive']}%", f"  ({d['positive']:+d})")
    with k[2]:
        ui.kpi("Negative sentiment", f"{b['negative']}% → {n['negative']}%", f"  ({d['negative']:+d})")
    st.write("")
    st.markdown(f"**Verdict:** {b['verdict']} → {n['verdict']}")
    st.plotly_chart(charts.compare_bars({"labels": ["Positive", "Neutral", "Negative"], "a_name": "Saved version",
                                         "b_name": "What-if version", "a": [b["positive"], b["neutral"], b["negative"]],
                                         "b": [n["positive"], n["neutral"], n["negative"]]}), use_container_width=True)
    if d["score"] > 0:
        st.success("This change improves the simulated result.")
    elif d["score"] < 0:
        st.warning("This change makes the simulated result worse.")
    else:
        st.info("No change in the score.")
    if st.button("Save this version as a new analysis"):
        try:
            with st.spinner("Saving…"):
                run_analysis(res["new_data"])
            st.session_state.pop("wi_result", None)
            st.success("Saved as a new report. Find it in Analysis History.")
        except PermissionError as exc:
            st.error(str(exc))
        except Exception as exc:  # noqa: BLE001
            st.error(f"Could not save ({type(exc).__name__}).")
ui.note()
