# Architecture

Streamlit pages → `utils/` (state, UI, charts, validation, exporters) → `services/` → `modules/` and SQLite.

| Layer | Files | Job |
|---|---|---|
| Pages | `app.py`, `pages/*.py` | 21 screens. Each starts with `ui.setup()`, which runs sign-in and the role check |
| Security | `utils/auth.py`, `services/accounts.py`, `services/mailer.py` | Login, roles, lockout, audit log, email, forgot-password codes |
| Intelligence | `services/intel.py`, `services/extras.py` | Market readiness, personas, competitor intelligence, pricing insights, launch scenarios, assistant answers; saved extras for the PDF |
| Workflow & business | `services/workflow.py`, `business.py`, `benchmark.py`, `utils/insights.py`, `utils/batch.py` | Decision status, forecasts, competitor position, batch CSV |
| UI helpers | `utils/ui.py`, `utils/charts.py` | Theme CSS, cards, Plotly figures (navy / electric blue / violet / cyan palette) |
| State | `utils/state.py` | Cached DB and AI service, `run_analysis`, `delete_report`, report picker |
| Logic (no UI) | `utils/validation.py`, `utils/exporters.py` | Form checks, PDF/JSON/CSV |
| Engine | `services/demo_engine.py`, `scoring.py` | 150 simulated customers → every figure in the report |
| AI | `services/ai_service.py` | Gemini with JSON schema, model fallback, answer repair, safe fallback to demo |
| Output | `services/pdf_report.py`, `compare.py` | PDF (ReportLab), comparison |
| Platform | `modules/module1…10` | Personas, behaviour, memory, psychology, interviews, product tests, journeys, analytics, experiment storage |
| Data | `database.py`, `services/experiments.py` | `analyses` table + Module 9/10 experiment tables in one SQLite file |

Scoring: interest = 50% simulated purchase intent + 50% scaled average rating, minus a penalty for thin product details. High ≥ 65, Medium 40–64, Low < 40. High Risk if score < 40 or negative ≥ 55%; Promising if score ≥ 60 and negative ≤ 30%; otherwise Needs Improvement. Same input always gives the same result.


Market readiness (0-100): sentiment 20, purchase interest 25, uniqueness 15, pricing suitability 15, audience suitability 15, risks 10. Bands: 80+ Strong Market Potential, 60-79 Promising with Improvements, 40-59 Needs Further Validation, below 40 High Market Risk. The category is never higher than the final recommendation allows.

Sidebar: the built-in page list is hidden by CSS and replaced by `ui.NAV` (grouped expanders with `st.page_link`). A test checks every page file appears in `NAV` once.
