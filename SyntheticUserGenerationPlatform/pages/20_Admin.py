import pandas as pd
import streamlit as st

from config import BASE_DIR, Config
from services import accounts, mailer
from utils import auth, lab, ui
from utils.state import get_ai

ui.setup("Admin", "🛡️", permission="admin")
ui.header("Administration", "Team accounts, activity log and system health.", "🛡️", "Admin")
DB = Config.DATABASE
tab1, tab2, tab3 = st.tabs(["Team", "Activity log", "System"])

with tab1:
    users = accounts.list_users(DB)
    st.dataframe(pd.DataFrame([{"User": u["username"], "Name": u["full_name"], "Email": u["email"] or "-", "Role": u["role"],
                                "Active": bool(u["active"]), "Created": u["created_at"][:10],
                                "Last sign-in": (u["last_login"] or "never")[:16].replace("T", " ")} for u in users]),
                 use_container_width=True, hide_index=True)
    st.caption("Admin: everything, including this page. Analyst: run analyses, change decisions, delete reports. "
               "Viewer: read reports and exports only.")
    st.subheader("Add a team member")
    with st.form("add_user", clear_on_submit=True):
        c1, c2 = st.columns(2)
        full = c1.text_input("Full name", max_chars=80)
        uname = c2.text_input("Username", max_chars=32)
        c3, c4, c5 = st.columns(3)
        mail = c3.text_input("Email (for password reset)", max_chars=120)
        pw = c4.text_input("Temporary password", type="password", max_chars=128)
        role = c5.selectbox("Role", list(accounts.ROLES), index=1)
        if st.form_submit_button("Create user", type="primary"):
            try:
                accounts.create_user(DB, uname, pw, role, full, actor=auth.actor(), email=mail)
                st.success(f"Created {uname.strip()} as {role}.")
            except accounts.AccountError as exc:
                st.error(str(exc))
    st.subheader("Change a user")
    names = [u["username"] for u in users]
    if not names:
        st.info("There are no accounts yet. Accounts are created when sign-in is on (AUTH_ENABLED=true).")
    else:
        who = st.selectbox("User", names, key="adm_user")
        current = next(u for u in users if u["username"] == who)
        new_mail = st.text_input("Email", value=current["email"], max_chars=120, key=f"adm_mail_{who}")
        if st.button("Save email", key="adm_mail_save"):
            try:
                accounts.set_email(DB, who, new_mail, auth.actor())
                st.success("Email updated.")
                st.rerun()
            except accounts.AccountError as exc:
                st.error(str(exc))
        c1, c2, c3 = st.columns(3)
        new_role = c1.selectbox("Role", list(accounts.ROLES), index=list(accounts.ROLES).index(current["role"]), key="adm_role")
        if c1.button("Save role"):
            try:
                accounts.set_role(DB, who, new_role, auth.actor())
                st.success("Role updated.")
                st.rerun()
            except accounts.AccountError as exc:
                st.error(str(exc))
        label = "Disable account" if current["active"] else "Enable account"
        c2.markdown("Account status")
        c2.caption("Active" if current["active"] else "Disabled")
        if c2.button(label):
            try:
                accounts.set_active(DB, who, not current["active"], auth.actor())
                st.success("Account updated.")
                st.rerun()
            except accounts.AccountError as exc:
                st.error(str(exc))
        new_pw = c3.text_input("New password", type="password", max_chars=128, key="adm_pw")
        if c3.button("Reset password"):
            try:
                accounts.reset_password(DB, who, new_pw, auth.actor())
                st.success("Password reset.")
            except accounts.AccountError as exc:
                st.error(str(exc))

with tab2:
    f1, f2, f3 = st.columns(3)
    who_f = f1.selectbox("User", ["All users"] + [u["username"] for u in accounts.list_users(DB)], key="log_user")
    act_f = f2.text_input("Action contains / equals", max_chars=40, key="log_action")
    limit = f3.slider("Rows", 50, 1000, 300, 50, key="log_limit")
    entries = accounts.audit(DB, limit, "" if who_f == "All users" else who_f, act_f.strip())
    log_df = pd.DataFrame(entries)
    if log_df.empty:
        st.info("No matching activity yet.")
    else:
        st.dataframe(log_df.rename(columns={"ts": "When (UTC)", "username": "User", "action": "Action", "detail": "Detail"}),
                     use_container_width=True, hide_index=True)
        st.download_button("Download log as CSV", ("﻿" + log_df.to_csv(index=False)).encode("utf-8"),
                           "SyntheticUsers_activity_log.csv", "text/csv")

with tab3:
    ai = get_ai()
    info = lab.database_info()
    k = st.columns(4)
    with k[0]:
        ui.kpi("Analysis engine", "Gemini" if ai.live else "Demo")
    with k[1]:
        ui.kpi("Sign-in", "On" if Config.AUTH_ENABLED else "Off")
    with k[2]:
        ui.kpi("Database size", f"{info['size_kb']}", " KB")
    with k[3]:
        ui.kpi("Session timeout", f"{Config.SESSION_MINUTES}", " min")
    st.write("")
    st.markdown("**Settings in use**")
    st.table({"Setting": ["AI mode", "Model", "Fallback models", "Database file"],
              "Value": [ai.mode_label, Config.GEMINI_MODEL if ai.live else "-",
                        ", ".join(Config.GEMINI_FALLBACK_MODELS) if ai.live else "-", info["path"]]})
    st.markdown("**Database rows (Module 9 tables)**")
    st.json(info["counts"])
    st.markdown("**Health checks**")
    st.markdown("**Email for password reset**")
    if mailer.configured():
        st.markdown(f"✅ Email is sent through **{Config.SMTP_HOST}**.")
        me = accounts.get_user(DB, auth.actor()) or {}
        if me.get("email") and st.button("Send a test email to me", key="adm_test_mail"):
            try:
                mailer.send(me["email"], f"{Config.APP_NAME}: test email", "SMTP is working.")
                st.success(f"Test email sent to {me['email']}.")
            except mailer.MailError as exc:
                st.error(str(exc))
    else:
        st.markdown("⚠️ Email is **not set up**. Reset codes are printed in the terminal that runs Streamlit. "
                    "Add SMTP_HOST and the other SMTP_ lines to `.env` to send real emails.")
    checks = [("Database file exists", info["exists"]), ("Reports folder exists", (BASE_DIR / "reports").exists()),
              ("Gemini key configured", ai.live)]
    for name, ok in checks:
        st.markdown(f"{'✅' if ok else '⚠️'} {name}" + ("" if ok or name != "Gemini key configured" else " (demo mode is fine for testing)"))
    st.download_button("Download a backup of the whole database", lab.backup_bytes(), "synthetic_users_backup.db",
                       "application/octet-stream", key="adm_backup")
    st.caption("The backup includes accounts (password hashes, not passwords), reports, decisions and the activity log. "
               "Store it somewhere safe.")
