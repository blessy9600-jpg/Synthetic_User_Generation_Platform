# Synthetic User Generation Platform

Predict how customers may react to a product before you launch it.

The platform creates a population of fictional customers, each with an age, occupation, budget, city, interests and shopping behaviour that fit together like a real person's. It then simulates how each one reacts to a product and turns the results into a decision report: purchase interest, ratings, sentiment, customer personas, pricing advice and a market readiness score.

> **Note:** all results are simulated. The customers are fictional and the numbers are not survey results or validated market research.

## Features

- **Product analysis:** enter a product (name, category, price, features, USP, competitors, target audience) and simulate 150 customers.
- **Realistic synthetic users:** age fits the occupation, budget depends on age and occupation, and interests follow the job.
- **Market readiness score (0–100):** six weighted factors with strengths, weaknesses and improvements.
- **Customer insights and personas:** segments, objections and fictional customer profiles with feedback.
- **Smart pricing:** price curve, margin, optimizer and what-if scenarios.
- **Competitor intelligence and SWOT:** side-by-side comparison and a four-box SWOT with download.
- **Launch simulator and business case:** compare launch scenarios and estimate revenue, profit and break-even.
- **Dashboard, history and comparison:** filters, KPI cards, saved analyses, decision status and review notes.
- **Reports:** PDF, JSON and CSV export.
- **Accounts and roles:** admin, analyst and viewer, with password reset.
- **Colour themes:** four selectable themes (Executive Navy is the default).
- **Optional AI writing:** uses Gemini when an API key is set, and runs fully offline in demo mode otherwise.

## Tech stack

Python · Streamlit · Plotly · Pandas · SQLite · ReportLab · Pydantic · python-dotenv · Google Gemini (optional)

## Getting started

**Requirements:** Python 3.10 or newer (recommended).

```bash
git clone https://github.com/blessy9600-jpg/Synthetic_User_Generation_Platform.git
cd Synthetic_User_Generation_Platform

python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows PowerShell
# source .venv/bin/activate       # macOS / Linux

pip install -r requirements.txt

copy .env.example .env            # Windows  (macOS / Linux: cp .env.example .env)

streamlit run app.py
```

The app opens at http://localhost:8501. The first time you open it, it asks you to create the admin account. It works immediately in demo mode with no API key.

If PowerShell blocks the activation script, run `Set-ExecutionPolicy -Scope Process Bypass` and try again.

## Configuration

Settings are read from a `.env` file (never commit it). See `.env.example`.

| Setting | Purpose |
|---|---|
| `GEMINI_API_KEY` | Optional. Enables Gemini for the written analysis and assistant. Leave empty for demo mode. |
| `AUTH_ENABLED` | `true` requires sign-in. `false` is single-user mode for a local demo. |
| `SESSION_MINUTES` | Minutes of inactivity before sign-out (default 120). |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | Optional. Sends password-reset emails. If `SMTP_HOST` is empty, the reset code is printed in the terminal. |

## Project structure

```
app.py          Home page and navigation
pages/          One file per page of the app
modules/        Modules 1-10: persona, behaviour, memory, psychology,
                interview, product testing, journey, agents, database, experiments
services/       Simulation engine, scoring, pricing, reports, accounts, mailer
utils/          UI, themes, charts, validation, exports
database/       SQLite database (created on first run)
assets/         Logo and sample product CSV
tests/          Automated tests
docs/           Architecture notes
```

How it fits together: `modules/` generate and simulate the customers, `services/demo_engine.py` turns the simulation into a report, `services/ai_service.py` can optionally ask Gemini to write the analysis from that evidence, and results are saved in SQLite. See `docs/ARCHITECTURE.md` for details.

## Security

- Passwords are 8+ characters with an uppercase letter and a digit, stored as salted PBKDF2-HMAC-SHA256 hashes. Plain-text passwords are never stored.
- Five wrong passwords lock an account for five minutes. Sessions expire after inactivity.
- Roles control who can view, create, delete and administer.
- Password-reset codes are stored hashed, expire in 15 minutes and work once.
- Database queries are parameterised, user text is HTML-escaped, CSV exports guard against formula injection, and the admin SQL console only allows `SELECT`.
- API keys and credentials live in `.env`, which is excluded from the repository.

## Tests

```bash
python -W ignore -m unittest discover -s tests -t .
```

The tests cover the simulation engine, scoring, validation, exports, accounts, modules 1-10 and every page. The page tests run against a stand-in for Streamlit, so they check that the page code runs end to end, not how each screen looks. Please open each page once after installing.

## Limitations

- Results come from a rule-based simulation, not real customers or market data.
- Competitor and pricing output depends on what you enter. Nothing about a real competitor is looked up.
- Simulated shopper budgets top out at ₹30,000, so very expensive products always score low.
- Gemini mode needs an API key and internet access. Without a key the app uses the demo engine.
- To reset all data, stop the app and delete `database/synthetic_users.db`.
