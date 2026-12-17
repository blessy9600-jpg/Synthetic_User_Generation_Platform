import json

import streamlit as st

from services import intel
from utils import ui
from utils.state import pick_report

ui.setup("Persona Generator", "👥")
ui.header("Customer Persona Generator", "Fictional customer profiles built from the simulated market for this product.",
          "👥", "Analysis")
a = pick_report("pg_report")
if not a:
    st.stop()

c1, c2 = st.columns([1, 2])
count = c1.slider("Number of personas", 3, 8, 6, key="pg_count", help="Each persona is a different simulated customer.")
only = c2.selectbox("Show", ["All", "High", "Medium", "Low"], key="pg_filter",
                    help="Filter by how interested the persona is in buying.")
ui.note("These are AI-generated fictional profiles drawn from simulated customers. They are not real people or surveyed customers.")

with st.spinner("Generating personas…"):
    cards = intel.persona_cards(a, count)
shown = [p for p in cards if only == "All" or p["purchase_interest"] == only]
if not shown:
    st.info("No persona matches that filter. Choose All or a different level.")
if shown:
    ui.persona_grid(shown)

if shown:
    st.download_button("Download personas (JSON)", json.dumps(shown, indent=2, ensure_ascii=False),
                       file_name="personas.json", mime="application/json")
