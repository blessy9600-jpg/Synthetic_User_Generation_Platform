import pandas as pd
import streamlit as st

from config import CATEGORIES, Config
from services import accounts, workflow
from utils import auth, ui
from utils.state import delete_report, get_db

user = ui.setup("Analysis History", "🗂️")
ui.header("Analysis History", "Search, review decisions, export and manage reports.", "🗂️", "Reports")

f1, f2, f3 = st.columns([2, 1, 1])
search = f1.text_input("Search by product name", max_chars=100)
category = f2.selectbox("Category", ["All categories"] + CATEGORIES)
status_filter = f3.selectbox("Decision status", ["All statuses"] + list(workflow.STATUSES))
rows = get_db().list(search.strip(), "" if category == "All categories" else category, limit=200)
status_of = workflow.statuses(Config.DATABASE)
if status_filter != "All statuses":
    rows = [r for r in rows if status_of.get(r["id"], "Draft") == status_filter]

if not rows:
    st.info("No matching reports." if (search or category != "All categories" or status_filter != "All statuses")
            else "No reports yet.")
    if accounts.can(auth.role(), "create"):
        st.page_link("pages/2_Product_Analysis.py", label="Analyze a product", icon="🚀")
    st.stop()

table = pd.DataFrame([{"ID": r["id"], "Product": r["product_name"], "Category": r["category"],
                       "Price (Rs.)": r["price"], "Score": r["purchase_score"], "Level": r["interest_level"],
                       "Verdict": r["verdict"], "Decision": status_of.get(r["id"], "Draft"),
                       "Date": r["created_at"][:16].replace("T", " ")} for r in rows])
st.dataframe(table, use_container_width=True, hide_index=True)

export = pd.DataFrame([{"ID": r["id"], "Product": r["product_name"], "Category": r["category"], "Price": r["price"],
                        "Score": r["purchase_score"], "Level": r["interest_level"], "Positive %": r["positive"],
                        "Neutral %": r["neutral"], "Negative %": r["negative"], "Verdict": r["verdict"],
                        "Decision": status_of.get(r["id"], "Draft"), "Date": r["created_at"]} for r in rows])
for col in ("Product", "Category"):  # stop spreadsheet formula injection
    export[col] = export[col].map(lambda v: "'" + v if v[:1] in "=+-@" else v)
st.download_button("Download history as CSV", ("﻿" + export.to_csv(index=False)).encode("utf-8"),
                   "SyntheticUsers_history.csv", "text/csv")

st.subheader("Review and decide")
ids = [r["id"] for r in rows]
names = {r["id"]: f"{r['product_name']}  ·  #{r['id']}" for r in rows}
chosen = st.selectbox("Report", ids, format_func=names.get)
wf = workflow.get(Config.DATABASE, chosen)
c1, c2 = st.columns([1, 2])
with c1:
    st.markdown("**Current decision**")
    ui.status_badge(wf["status"])
    if wf["owner"]:
        st.caption(f"Owner: {wf['owner']}" + (f" · last changed by {wf['updated_by']}" if wf["updated_by"] else ""))
    if st.button("View report", type="primary"):
        st.session_state["report_id"] = chosen
        st.switch_page("pages/4_Customer_Insights.py")
with c2:
    if accounts.can(auth.role(), "create"):
        new_status = st.selectbox("Change decision to", list(workflow.STATUSES),
                                  index=list(workflow.STATUSES).index(wf["status"]), key="wf_status")
        if st.button("Update decision"):
            workflow.set_status(Config.DATABASE, chosen, new_status, auth.actor())
            accounts.log(Config.DATABASE, auth.actor(), "decision_changed", f"#{chosen} -> {new_status}")
            st.success(f"Decision set to {new_status}.")
            st.rerun()
        note = st.text_area("Add a review note", max_chars=1000, height=80, key="wf_note")
        if st.button("Save note"):
            try:
                workflow.add_note(Config.DATABASE, chosen, auth.actor(), note)
                st.success("Note saved.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    else:
        st.info("Your role can read reports but not change decisions.")
if wf["notes"]:
    st.markdown("**Review notes**")
    for n in wf["notes"]:
        st.markdown(f"- **{n['username']}** ({n['created_at'][:16].replace('T', ' ')}): {n['note']}")

if accounts.can(auth.role(), "delete"):
    st.subheader("Delete")
    confirm = st.checkbox("I want to delete this report permanently")
    if st.button("Delete report", disabled=not confirm):
        try:
            if delete_report(chosen):
                st.success("Report deleted.")
                st.rerun()
            else:
                st.error("That report no longer exists.")
        except PermissionError as exc:
            st.error(str(exc))
