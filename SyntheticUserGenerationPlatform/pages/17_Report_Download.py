import streamlit as st

from config import Config
from services import extras
from utils import exporters, ui
from utils.state import pick_report

ui.setup("Report Download", "📄")
ui.header("Download Report", "PDF, JSON and CSV exports of any report.", "📄", "Reports")
a = pick_report("rd_report")
if not a:
    st.stop()
r = a["result"]
st.write(f"**{a['product_name']}** · score {r['purchase_interest']['score']} · {r['recommendation']['verdict']}")
ui.note(r["disclaimer"])

saved = {k: extras.get(Config.DATABASE, a["id"], k) for k in extras.KINDS}
saved = {k: v for k, v in saved.items() if v}
try:
    with st.spinner("Building the PDF…"):
        pdf = exporters.pdf_bytes(a, saved)
except Exception as exc:  # noqa: BLE001
    pdf = None
    st.error(f"The PDF could not be created ({type(exc).__name__}).")

c = st.columns(3)
if pdf:
    c[0].download_button("Download PDF report", pdf, exporters.filename(a, "pdf"), "application/pdf", type="primary")
c[1].download_button("Download JSON data", exporters.json_bytes(a), exporters.filename(a, "json"), "application/json")
c[2].download_button("Download CSV summary", exporters.csv_bytes(a), exporters.filename(a, "csv"), "text/csv")

if pdf and st.button("Also save a copy in the reports folder"):
    path = exporters.save_pdf(a, extras_data=saved)
    st.success(f"Saved to reports/{path.name}")
st.markdown("**Included in the PDF:** product information, AI Market Readiness Score, sentiment and purchase interest, "
            "customer personas, SWOT, risks, recommendations and the final AI assessment."
            + (" Also included from your saved work: " + ", ".join({"competitors": "competitor analysis",
                                                                    "pricing": "pricing insights"}[k] for k in saved) + "."
               if saved else " Save a competitor comparison or pricing analysis on its page to add it here."))
