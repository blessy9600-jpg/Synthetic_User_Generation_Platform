import pandas as pd
import streamlit as st

from utils import batch, charts, ui
from utils.state import run_analysis

ui.setup("Batch Analysis", "📦", permission="create")
ui.header("Batch Analysis", f"Analyze up to {batch.MAX_ROWS} products from one CSV file and rank them.", "📦", "Analysis")

st.download_button("Download CSV template", batch.TEMPLATE.encode("utf-8"), "SyntheticUsers_batch_template.csv", "text/csv")
st.caption("Required columns: name, category, description, target_audience, price. Optional: features, usp, competitors. "
           "Category must be one of the categories on the Product Analysis page.")
upload = st.file_uploader("Upload your CSV file", type=["csv"], accept_multiple_files=False, key="batch_upload")

if upload is None:
    st.info("Upload a file to begin.")
    st.stop()

try:
    rows = batch.parse(upload.getvalue())
except batch.BatchError as exc:
    st.error(str(exc))
    st.stop()

valid = [r for r in rows if r["data"]]
bad = [r for r in rows if not r["data"]]
k = st.columns(3)
with k[0]:
    ui.kpi("Rows read", len(rows))
with k[1]:
    ui.kpi("Ready to analyse", len(valid))
with k[2]:
    ui.kpi("Rows with problems", len(bad))
if bad:
    st.warning("These rows will be skipped. Fix them in the file and upload again if you need them.")
    st.dataframe(pd.DataFrame([{"Row": r["row"], "Problem": " ".join(r["errors"].values())} for r in bad]),
                 use_container_width=True, hide_index=True)
if valid:
    st.dataframe(pd.DataFrame([{"Row": r["row"], "Product": r["data"]["name"], "Category": r["data"]["category"],
                                "Price (Rs.)": r["data"]["price"]} for r in valid]),
                 use_container_width=True, hide_index=True)

if valid and st.button("Run batch analysis", type="primary"):
    results, progress = [], st.progress(0.0)
    for i, r in enumerate(valid, start=1):
        try:
            report_id = run_analysis(r["data"])
            from utils.state import get_db
            a = get_db().get(report_id)
            results.append({"Report": report_id, "Product": r["data"]["name"], "Score": a["purchase_score"],
                            "Level": a["interest_level"], "Verdict": a["verdict"], "Positive %": a["positive"],
                            "Negative %": a["negative"], "Status": "Done"})
        except PermissionError as exc:
            st.error(str(exc))
            break
        except Exception as exc:  # noqa: BLE001
            results.append({"Report": None, "Product": r["data"]["name"], "Score": None, "Level": "", "Verdict": "",
                            "Positive %": None, "Negative %": None, "Status": f"Failed ({type(exc).__name__})"})
        progress.progress(i / len(valid))
    st.session_state["batch_results"] = results

results = st.session_state.get("batch_results")
if results:
    st.success(f"Finished: {sum(1 for r in results if r['Status'] == 'Done')} of {len(results)} analysed.")
    df = pd.DataFrame(results)
    done = df[df["Status"] == "Done"].sort_values("Score", ascending=False)
    st.subheader("Ranking")
    st.dataframe(df.sort_values("Score", ascending=False, na_position="last"), use_container_width=True, hide_index=True)
    if len(done):
        st.plotly_chart(charts.score_bar(done["Product"].tolist(), done["Score"].tolist()), use_container_width=True)
    safe = df.copy()
    safe["Product"] = safe["Product"].map(lambda v: "'" + v if v[:1] in "=+-@" else v)
    st.download_button("Download results as CSV", ("﻿" + safe.to_csv(index=False)).encode("utf-8"),
                       "SyntheticUsers_batch_results.csv", "text/csv")
    ui.note()
