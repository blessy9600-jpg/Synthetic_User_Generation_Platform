# SYNTHETIC USER GENERATION PLATFORM

Predict how customers may react to a product before you launch it. A Streamlit web app built on the Synthetic User Platform modules (`modules/`, Modules 1–10). Run it with `streamlit run app.py`.

> All results are **simulated**. The customers are fictional and the numbers are not survey results or validated market research. Every page and the PDF say so.

## What is new in the Professional Edition
| Request | Where it is |
|---|---|
| New design: midnight navy, electric blue, violet, cyan on `#F5F7FC`, animated hero, hover effects, tooltips | Every page (`utils/ui.py`, `.streamlit/config.toml`) |
| Landing page: hero, live example, Start Analysis / Explore Dashboard, features, How it works, Why, Technology, footer | Home (`app.py`) |
| Advanced dashboard: 5 metric cards with trends, filters (category, name, date), 6 Plotly charts | 1 Dashboard |
| AI Market Readiness Score (circular score, six factors, strengths, weaknesses, improvements, the 80/60/40 bands) | 6 Market Readiness |
| Competitor Intelligence (your input vs AI suggestions, feature matrix, pricing gaps, opportunities) | 8 Competitor Intelligence |
| AI Customer Persona Generator (profile cards) | 7 Persona Generator |
| Smart Pricing Insights (cost, margin, sensitivity, scenarios, risks) | 9 Smart Pricing |
| Product SWOT with download | 10 SWOT Analysis |
| AI Product Improvement Assistant (uses Gemini when a key is set) | 11 AI Assistant |
| Product Launch Simulator (price, audience, features, marketing strategy) | 12 Launch Simulator |
| Premium PDF: branding, readiness, sentiment, personas, SWOT, competitors, pricing, risks, final assessment, "Page x of y" | 17 Report Download |
| Confirm before delete, spinners, toasts, input checks, empty states, tooltips | Throughout |

All earlier features are kept: batch analysis, history with decision workflow and notes, business case, comparison, Synthetic Users, Module Lab, sign-in with roles and an admin area.

## Pages
The sidebar groups them by what you are doing: **Start** (Home, Dashboard), **Analyse** (pages 2-5, 7), **Strategy** (6, 8-14 and the AI Assistant), **Decide and share** (15-17), **Lab** (18-19) and **Account** (20-21). The category you are in opens automatically; Admin only appears for admins.

| # | Page | What it does |
|---|---|---|
| 1 | Dashboard | Filters, 5 KPI cards, sentiment, interest, categories, performance, trend, verdicts, decision pipeline |
| 2 | Product Analysis | Describe a product, simulate 150 customers, get a full report |
| 3 | Batch Analysis | Upload a CSV (max 25 products, template and sample in `assets/`) |
| 4 | Customer Insights | Segments, objections, personas, ask the personas |
| 5 | Product Insights | Strengths, problems, improvements, simulation evidence |
| 6 | Market Readiness | AI Market Readiness Score, launch checklist, action plan |
| 7 | Persona Generator | 3 to 8 fictional customer profiles, JSON download |
| 8 | Competitor Intelligence | Competitor comparison, plus price and rating position |
| 9 | Smart Pricing | Pricing insights with cost and margin, plus the price curve and optimizer |
| 10 | SWOT Analysis | Four cards, text and CSV download |
| 11 | AI Assistant | Chat about how to improve the product |
| 12 | Launch Simulator | Compare up to 3 launch scenarios |
| 13 | What-If Simulator | Change one thing and compare before saving |
| 14 | Business Case | Low/Base/High revenue, profit and break-even (from your assumptions) |
| 15 | Product Comparison | Two saved analyses side by side |
| 16 | Analysis History | Search, decision status, review notes, CSV export, delete with confirmation |
| 17 | Report Download | PDF, JSON and CSV |
| 18 | Synthetic Users | Modules 1, 2, 4 and 10 |
| 19 | Module Lab | Modules 3 and 5-9 |
| 20 | Admin (admin only) | Team, activity log, system health, backup |
| 21 | My Account | Change password |

## Sign-in, roles and security
The first time you open the app it asks you to create the **admin account**. After that everyone signs in.

| Role | View | Create analyses | Delete | Admin page |
|---|---|---|---|---|
| viewer | yes | no | no | no |
| analyst | yes | yes | yes | no |
| admin | yes | yes | yes | yes |

- Passwords: 8+ characters with an uppercase letter and a digit; stored as PBKDF2-HMAC-SHA256 (200,000 rounds) with a random salt.
- Five wrong passwords lock that user for five minutes. Sessions end after `SESSION_MINUTES` (default 120).
- Every sign-in, creation, status change and deletion goes to the activity log (Admin page).
- CSV exports are protected against spreadsheet formula injection; user text is HTML-escaped; the SQL console only allows SELECT.
- The last active admin cannot be demoted or disabled.
- Each account can have an email address (set at first-run setup, by an admin, or on My Account with your password).
- **Forgot password?** on the sign-in page: enter your username or email, get an 8-character one-time code, then choose a new password. The code is stored only as a hash, works for 15 minutes, allows 5 guesses and one use, and the screen says the same thing whether or not the account exists. A successful reset also clears a lockout.
- For a single-person local demo, set `AUTH_ENABLED=false` in `.env` to skip sign-in (you act as a built-in admin).

## Email for password reset
Nothing to set up for a local demo: with `SMTP_HOST` empty, the reset code is **printed in the terminal window that runs Streamlit**. To send real emails, fill the `SMTP_` lines in `.env`. Example for Gmail: `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, `SMTP_USER=you@gmail.com`, `SMTP_PASSWORD=` a Google *App Password* (not your normal password), then restart the app. Admin > System shows whether email is set up and can send a test email. If the SMTP details are wrong the user is told the email could not be sent, and the details are never shown on screen.

## Colour themes
Use the **Colour theme** box at the bottom of the sidebar. Choices: Executive Navy (default), Slate Teal, Lavender Mist and Forest Green. The page, sidebar, cards and charts all change, and your choice is remembered for your account. PDF reports always use the navy palette.

## Database file
New installs create `database/synthetic_users.db`. If you are upgrading and your folder already has `database/productpulse.db` from the earlier version, the app keeps using that file, so your saved analyses are not lost.

## Module coverage
| Module | Where to find it in the app |
|---|---|
| 1 Personas | Synthetic Users (generate, save and load JSON) |
| 2 Behaviour, 4 Psychology | Synthetic Users (psychology description and scores) |
| 3 Interviews, 5 Memory | Module Lab > Interview |
| 6 Product testing | Module Lab > Product test and price sweep |
| 7 Customer journey | Module Lab > Journey and funnel |
| 8 Pipeline / agents | Module Lab > Pipeline |
| 9 Database | Module Lab > Database, Admin > System (backup), SELECT-only SQL console |
| 10 Experiments | Every analysis saves one; Module Lab > Experiments; Synthetic Users toolkit |

## How to run (Windows, VS Code)
To start it again later: open the folder in VS Code, then run `.venv\Scripts\Activate.ps1` and `streamlit run app.py`.

1. **Extract** `SyntheticUserGenerationPlatform.zip` (right-click > Extract All).
2. In VS Code choose **File > Open Folder** and open the `SyntheticUserGenerationPlatform` folder (the one that contains `app.py`).
3. Open the terminal (**Terminal > New Terminal**) and check you are in the right place: `dir app.py`
4. Create and activate a virtual environment:
   ```
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
   If PowerShell blocks it, run `Set-ExecutionPolicy -Scope Process Bypass` and try again. (On macOS/Linux: `source .venv/bin/activate`.)
5. Install the packages: `pip install -r requirements.txt`
6. Settings file: `copy .env.example .env` (macOS/Linux: `cp .env.example .env`)
7. Start the app: `streamlit run app.py`
8. Your browser opens at **http://localhost:8501**. If not, open that address yourself.

It works immediately in **demo mode** with no API key. Stop it with Ctrl+C.

## Using Gemini (optional)
Add your key to `.env`: `GEMINI_API_KEY=your_key_here`, then restart. The sidebar shows "Gemini · model" when it is active. If Gemini is unavailable or returns something unusable, the app falls back to the demo engine and shows a notice. Model names are set in `.env`; change them if Google retires one. The key is never displayed.

## Extra features
Price Optimizer, What-If Simulator, Launch Readiness (checklist, SWOT, action plan), "Ask the personas" on Customer Insights (Module 5), history export to CSV, and readiness plus SWOT inside the PDF. They are built on the existing engine and modules (`utils/insights.py`) and use simulated data like everything else.

## Look and feel
Soft lavender-blue page background with white cards, an indigo-to-violet hero, and a white sidebar. Colours are set in `.streamlit/config.toml` and `utils/ui.py`.

## How the modules connect
`modules/` (Modules 1–8) generate and simulate the customers → `services/demo_engine.py` turns the simulation into the report → `services/ai_service.py` optionally asks Gemini to write the analysis using that evidence → results are saved in `database/synthetic_users.db`, and each run's full experiment is also stored through Modules 9–10. See `docs/ARCHITECTURE.md`.

## Folder layout
```
app.py  pages/  utils/  services/  modules/  database/  reports/  assets/  tests/  docs/
```

## Tests
Run `python -W ignore -m unittest discover -s tests -t .` (76 tests: engine, validation, exports, accounts, workflow, business case, benchmark, batch, the new intelligence features, modules 1-10 and every page)..

## Honest notes
- The AI Assistant uses Gemini when a key is set. In demo mode it answers from your saved analysis and the simulated customers, so it can only answer the topics it knows (improvement, features, students, price, problems, differentiation).
- 'AI-generated' in demo mode means generated by the rule-based simulation engine. Only the written analysis and the assistant use Gemini.
- Competitor and pricing output depends on what you type. Nothing about a real competitor is looked up or invented.
- The example shown on the home page is calculated by the engine each time the app starts.
- **I could not run this inside real Streamlit.** The tests use a stand-in for Streamlit and Plotly, so they prove the logic and page code run, not how each screen looks. Open every page once after installing.
- The live Gemini call is untested; without a key the app uses the demo engine.
- The business case and benchmark are only as good as the numbers you enter.
- The page smoke tests run the pages against a stand-in for Streamlit, so they prove our code runs end to end but not that every Streamlit call looks right on screen. Please open each page once after installing.
- Plotly charts, Google Fonts and Gemini need internet.
- Simulated shopper budgets top out at ₹30,000, so very expensive products always score low.
- To reset all data, stop the app and delete `database/synthetic_users.db`.

## What the uploaded files were
Every PDF you uploaded was checked against `modules/`. They contain the original notebook code for Sessions 1–8 (persona, behaviour, memory, psychology, interview, product testing, journey, agents) and the Session 4 database code (`users`, `feedback` and `experiments` tables, `simulate_interview`, `simulate_product_testing`, `simulate_journey`, `generate_multiple_personas`). Each is covered by the matching module (1–10), which keeps the original functions and adds extras such as seeds, memory-based consistency, reactions, journeys and experiments. The last upload (`Module_.pdf`) is photos of that Session 4 code; I read it by eye, so tell me if any line looks different from your original.
`app.py` and the pages are the only new files; the modules were not rewritten, apart from one small change in Module 6 (`evaluate_product` also returns its pros and cons lists).
