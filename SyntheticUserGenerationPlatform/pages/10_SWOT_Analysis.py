import streamlit as st

from utils import insights, ui
from utils.state import pick_report

ui.setup("SWOT Analysis", "🧩")
ui.header("SWOT Analysis", "Strengths, weaknesses, opportunities and threats, built from the simulation.", "🧩", "Planning")
a = pick_report("sw_report")
if not a:
    st.stop()

sw = insights.swot(a)
ui.note("Strengths and weaknesses describe the product. Opportunities and threats come from simulated customers and the "
        "market you described. This is a starting point for discussion, not verified market research.")
c1, c2 = st.columns(2)
with c1:
    ui.swot_card("s", "Strengths · internal advantages", sw["Strengths"])
with c2:
    ui.swot_card("w", "Weaknesses · internal limitations", sw["Weaknesses"])
st.write("")
c3, c4 = st.columns(2)
with c3:
    ui.swot_card("o", "Opportunities · market chances", sw["Opportunities"])
with c4:
    ui.swot_card("t", "Threats · outside challenges", sw["Threats"])
st.write("")

lines = [f"SWOT analysis: {a['product_name']}", "Simulated analysis. Not real market research.", ""]
for title, items in sw.items():
    lines.append(title.upper())
    lines += [f"- {i}" for i in items] + [""]
txt = "\n".join(lines)
d1, d2, _ = st.columns([1, 1, 2])
with d1:
    st.download_button("Download SWOT (text)", txt, file_name=f"swot_{a['id']}.txt", mime="text/plain", type="primary")
with d2:
    csv = "Quadrant,Point\n" + "\n".join('"%s","%s"' % (t, i.replace('"', '""').lstrip("=+-@")) for t, items in sw.items() for i in items)
    st.download_button("Download SWOT (CSV)", csv, file_name=f"swot_{a['id']}.csv", mime="text/csv")
