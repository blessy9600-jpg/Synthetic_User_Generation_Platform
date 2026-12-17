import streamlit as st

from config import Config
from services import accounts
from utils import auth, ui

user = ui.setup("My Account", "🙍")
ui.header("My Account", "Your profile and password.", "🙍", "Account")
st.write(f"**{user.get('full_name') or user['username']}** · username `{user['username']}` · role **{user['role']}**")
if not Config.AUTH_ENABLED:
    st.info("Sign-in is switched off (AUTH_ENABLED=false), so there is no password to change. "
            "Turn it on in the .env file to use accounts.")
    st.stop()
me = accounts.get_user(Config.DATABASE, user["username"]) or {}
st.subheader("Email for password reset")
st.caption("Reset codes are sent here when you use 'Forgot password?'. Current email: "
           + (f"**{me.get('email')}**" if me.get("email") else "**none yet**"))
with st.form("email_form", clear_on_submit=True):
    new_email = st.text_input("New email address", max_chars=120, key="acc_email")
    pw_for_email = st.text_input("Your password (to confirm it is you)", type="password", max_chars=128, key="acc_email_pw")
    if st.form_submit_button("Save email", type="primary"):
        try:
            accounts.change_email(Config.DATABASE, user["username"], pw_for_email, new_email)
            st.success("Email saved.")
        except accounts.AccountError as exc:
            st.error(str(exc))
st.subheader("Change password")
with st.form("pw_form", clear_on_submit=True):
    old = st.text_input("Current password", type="password", max_chars=128)
    new = st.text_input("New password", type="password", max_chars=128)
    again = st.text_input("Repeat new password", type="password", max_chars=128)
    go = st.form_submit_button("Change password", type="primary")
if go:
    if new != again:
        st.error("The new passwords do not match.")
    else:
        try:
            accounts.change_password(Config.DATABASE, user["username"], old, new)
            st.success("Password changed.")
        except accounts.AccountError as exc:
            st.error(str(exc))
