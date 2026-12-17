# Presentation guide

- **What is it?** A Streamlit app that predicts customer reaction to a product using simulated customers.
- **No API key?** The demo engine reuses my Modules 1–8: 150 fictional customers react, and every number is calculated from those reactions. It is repeatable, not canned text.
- **What does Gemini add?** It writes the analysis using the simulation figures as evidence. If it fails, the demo engine takes over.
- **Modules 9–10?** Every analysis stores its full experiment in SQLite; deleting a report deletes it.
- **Is it real research?** No. It tells you what to test with real customers. Every screen says so.
- **Limits:** budgets cap at ₹30,000; Gemini depends on your key and model names; charts need internet.
- **Company features:** sign-in with roles, audit log, decision workflow with review notes, batch CSV analysis, price optimiser, business case, competitor benchmark, launch checklist.
- **New in the Professional Edition:** AI Market Readiness Score, Competitor Intelligence, Persona Generator, Smart Pricing, SWOT with download, AI Assistant, Launch Simulator, a filtered dashboard and a premium PDF.
- **Demo order (professional):** Home (live example) → Product Analysis → Market Readiness → Persona Generator → Competitor Intelligence → Smart Pricing → SWOT → AI Assistant → Launch Simulator → Dashboard → Report Download (PDF).
- **Old demo order:** Home → Product Analysis (fill example) → Customer Insights → Product Insights → analyse a second product → Comparison → Dashboard → History → Report Download.
