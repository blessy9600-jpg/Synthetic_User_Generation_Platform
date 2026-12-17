import streamlit as st

from config import CATEGORIES
from utils import ui
from utils.state import get_ai, get_db, run_analysis
from utils.validation import EXAMPLE, clean_form

ui.setup("Product Analysis", "🚀", permission="create")
ui.header("Product Analysis", "Describe a product and get a simulated market read.", "🚀", "Analysis")
st.write("Fill in what you know. Fields marked * are required. More detail gives a more useful report.")

KEYS = {"name": "f_name", "category": "f_category", "description": "f_description",
        "target_audience": "f_audience", "price": "f_price", "features": "f_features", "usp": "f_usp",
        "competitors": "f_competitors"}


def fill_example():
    for field, key in KEYS.items():
        st.session_state[key] = EXAMPLE[field]


st.button("Fill in an example product", on_click=fill_example)

with st.form("product_form"):
    a, b = st.columns(2)
    name = a.text_input("Product name *", key="f_name", max_chars=100)
    category = b.selectbox("Product category *", CATEGORIES, index=None, placeholder="Choose a category",
                           key="f_category")
    description = st.text_area("Product description *", key="f_description", max_chars=2000, height=110)
    c, d = st.columns(2)
    audience = c.text_input("Target audience *", key="f_audience", max_chars=300,
                            placeholder="e.g. College students aged 18-25")
    price = d.text_input("Expected selling price (Rs.) *", key="f_price", placeholder="e.g. 4999")
    features = st.text_area("Main product features", key="f_features", max_chars=1000, height=90)
    usp = st.text_input("Unique selling point (USP)", key="f_usp", max_chars=400)
    competitors = st.text_input("Competitors (optional)", key="f_competitors", max_chars=1000)
    submitted = st.form_submit_button("Analyze Product", type="primary")

if submitted:
    data, errors = clean_form({"name": name, "category": category or "", "description": description,
                               "target_audience": audience, "price": price, "features": features, "usp": usp,
                               "competitors": competitors})
    if errors:
        st.error("Please fix these before analysing:\n\n" + "\n".join(f"- {m}" for m in errors.values()))
    else:
        try:
            with st.spinner("Simulating customers and writing your report…"):
                report_id = run_analysis(data)
        except PermissionError as exc:
            st.error(str(exc))
        except Exception as exc:  # noqa: BLE001 - never show a traceback to the user
            st.error(f"The analysis could not be completed ({type(exc).__name__}). Please try again.")
        else:
            st.success("Analysis complete. The report has been saved to your history.")
            st.toast("Analysis saved", icon="✅")
            st.session_state["just_analysed"] = report_id

report_id = st.session_state.pop("just_analysed", None)
if report_id:
    a = get_db().get(report_id)
    r, meta = a["result"], a["meta"]
    if meta.get("warning"):
        st.warning(meta["warning"])
    st.divider()
    st.header(a["product_name"])
    ui.note(r["disclaimer"])
    k = st.columns(3)
    with k[0]:
        ui.kpi("Purchase interest", r["purchase_interest"]["score"], " / 100", icon="🎯",
               help="Simulated score from 0 to 100: half purchase intent, half average rating, minus a penalty for thin details.")
    with k[1]:
        ui.kpi("Interest level", r["purchase_interest"]["level"], icon="📶",
               help="High is 65 or more, Medium 40 to 64, Low below 40.")
    with k[2]:
        st.markdown('<div class="pp-kpi"><div class="k">Final recommendation</div></div>', unsafe_allow_html=True)
        ui.badge(r["recommendation"]["verdict"])
    st.subheader("Why this score")
    st.write(r["purchase_interest"]["explanation"])
    st.subheader("Final recommendation")
    st.write(r["recommendation"]["explanation"])
    st.subheader(f"Market opportunity: {r['market_opportunity']['level']}")
    st.write(r["market_opportunity"]["assessment"])
    st.write("**Keep exploring this report:**")
    n = st.columns(5)
    n[0].page_link("pages/6_Market_Readiness.py", label="Market readiness", icon="🧭")
    n[1].page_link("pages/4_Customer_Insights.py", label="Customer insights", icon="💬")
    n[2].page_link("pages/7_Persona_Generator.py", label="Personas", icon="👥")
    n[3].page_link("pages/10_SWOT_Analysis.py", label="SWOT", icon="🧩")
    n[4].page_link("pages/17_Report_Download.py", label="Download report", icon="📄")
else:
    st.caption("Mode: " + get_ai().mode_label)
