"""Shared app state: database, AI service and the 'current report' held in session_state."""
from __future__ import annotations

import streamlit as st

from config import Config
from database import Database
from services import accounts, demo_engine, experiments, extras, workflow
from services.ai_service import AIService
from utils import auth


@st.cache_resource(show_spinner=False)
def get_db() -> Database:
    return Database(Config.DATABASE)


@st.cache_resource(show_spinner=False)
def get_ai() -> AIService:
    return AIService(Config)


def run_analysis(data: dict) -> int:
    """Analyse a cleaned product dict, save it (plus its Module 9/10 experiment) and return the report id."""
    if not accounts.can(auth.role(), "create"):
        raise PermissionError("Your role cannot create analyses.")
    ai, db = get_ai(), get_db()
    result, meta = ai.analyse(data)
    meta["created_by"] = auth.actor()
    exp_id = experiments.save(Config.DATABASE, demo_engine.simulate(data))
    if exp_id:
        meta["experiment_id"] = exp_id
    report_id = db.save(data, result, meta)
    workflow.set_status(Config.DATABASE, report_id, "Draft", auth.actor(), owner=auth.actor())
    accounts.log(Config.DATABASE, auth.actor(), "analysis_created", f"#{report_id} {data['name']} ({meta.get('mode')})")
    st.session_state["report_id"] = report_id
    return report_id


def delete_report(report_id: int) -> bool:
    if not accounts.can(auth.role(), "delete"):
        raise PermissionError("Your role cannot delete reports.")
    db = get_db()
    a = db.get(report_id)
    if not a:
        return False
    experiments.delete(Config.DATABASE, a["meta"].get("experiment_id"))
    db.delete(report_id)
    workflow.remove(Config.DATABASE, report_id)
    extras.remove(Config.DATABASE, report_id)
    accounts.log(Config.DATABASE, auth.actor(), "analysis_deleted", f"#{report_id} {a['product_name']}")
    if st.session_state.get("report_id") == report_id:
        st.session_state.pop("report_id", None)
    return True


def pick_report(key: str, label: str = "Choose a report"):
    """Selectbox of saved reports, defaulting to the one just analysed. Returns the analysis dict or None."""
    rows = get_db().list(limit=200)
    if not rows:
        st.info("No analyses yet. Run your first one on the **Product Analysis** page.")
        st.page_link("pages/2_Product_Analysis.py", label="Analyze a product", icon="🚀")
        return None
    ids = [r["id"] for r in rows]
    current = st.session_state.get("report_id")
    index = ids.index(current) if current in ids else 0
    names = {r["id"]: f"{r['product_name']}  ·  #{r['id']}  ·  score {r['purchase_score']}" for r in rows}
    chosen = st.selectbox(label, ids, index=index, format_func=names.get, key=key)
    st.session_state["report_id"] = chosen
    return get_db().get(chosen)
