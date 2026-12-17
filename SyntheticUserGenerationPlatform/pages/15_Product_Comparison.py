import streamlit as st

from services import compare as compare_service
from utils import charts, ui
from utils.state import get_db

ui.setup("Product Comparison", "⚖️")
ui.header("Compare Products", "Two saved analyses side by side.", "⚖️", "Reports")
rows = get_db().list(limit=200)
if len(rows) < 2:
    st.info("You need at least two saved analyses to compare. Analyze another product first.")
    st.page_link("pages/2_Product_Analysis.py", label="Analyze a product", icon="🚀")
    st.stop()

ids = [r["id"] for r in rows]
names = {r["id"]: f"{r['product_name']}  ·  #{r['id']}  ·  score {r['purchase_score']}" for r in rows}
current = st.session_state.get("report_id")
c1, c2 = st.columns(2)
a_id = c1.selectbox("Product A", ids, index=ids.index(current) if current in ids else 0, format_func=names.get)
b_options = [i for i in ids if i != a_id]
b_id = c2.selectbox("Product B", b_options, format_func=names.get)

a, b = get_db().get(a_id), get_db().get(b_id)
if not a or not b:
    st.error("One of the selected reports no longer exists. Refresh the page.")
    st.stop()
cmp = compare_service.compare(a, b)
st.info(cmp["headline"])

st.subheader("Metrics")
table = {"Metric": [], a["product_name"]: [], b["product_name"]: [], "Better": []}
for m in cmp["metrics"]:
    table["Metric"].append(m["label"])
    table[a["product_name"]].append(str(m["a"]))
    table[b["product_name"]].append(str(m["b"]))
    table["Better"].append({"a": a["product_name"], "b": b["product_name"]}.get(m["better"], "-"))
st.dataframe(table, use_container_width=True, hide_index=True)

st.subheader("Sentiment side by side")
st.plotly_chart(charts.compare_bars(cmp["chart"]), use_container_width=True)

left, right = st.columns(2)
for col, side, p in ((left, "a", a), (right, "b", b)):
    with col:
        st.subheader(p["product_name"])
        st.markdown("**Strengths**")
        ui.bullets(cmp["strengths"][side])
        st.markdown("**Weaknesses**")
        ui.bullets(cmp["weaknesses"][side])
        st.markdown("**Improvements**")
        ui.bullets(cmp["improvements"][side])
ui.note()
