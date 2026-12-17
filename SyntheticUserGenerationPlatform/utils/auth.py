"""Sign-in glue for Streamlit. The rules (hashing, roles, lockout) live in services/accounts.py."""
from __future__ import annotations

import time

import streamlit as st

from config import Config
from services import accounts, mailer

LOCAL_USER = {"username": "local", "full_name": "Local user", "role": "admin"}


def current_user() -> dict | None:
    """The signed-in user, or the built-in local admin when AUTH_ENABLED is false."""
    if not Config.AUTH_ENABLED:
        return LOCAL_USER
    user = st.session_state.get("user")
    if user and time.time() - st.session_state.get("last_seen", 0) > Config.SESSION_MINUTES * 60:
        sign_out("session_expired")
        return None
    if user:
        st.session_state["last_seen"] = time.time()
    return user


def actor() -> str:
    user = current_user()
    return user["username"] if user else "anonymous"


def role() -> str:
    user = current_user()
    return user["role"] if user else "none"


def sign_in(user: dict) -> None:
    st.session_state["user"] = user
    st.session_state["last_seen"] = time.time()


def sign_out(reason: str = "logout") -> None:
    user = st.session_state.pop("user", None)
    if user:
        accounts.log(Config.DATABASE, user["username"], reason, "")


def gate() -> dict:
    """Return the signed-in user, or show the sign-in (or first-run setup) form and stop the page."""
    user = current_user()
    if user:
        return user
    st.markdown("<div style='height:2rem'></div>", unsafe_allow_html=True)
    _, middle, _ = st.columns([1, 1.4, 1])
    with middle:
        st.markdown(f'<div class="pp-login-title"><div class="pp-login-ico">📈</div>'
                    f'<div class="pp-login-name">{Config.APP_NAME}</div>'
                    f'<div class="pp-login-sub">Private workspace. Sign in to continue.</div></div>', unsafe_allow_html=True)
        if not accounts.has_users(Config.DATABASE):
            _first_run(middle)
        else:
            _login_form()
    st.stop()


def send_reset_code(identifier: str) -> str:
    """Create a reset code and deliver it. Returns the delivery mode ('smtp' or 'console').

    The caller shows the same message whether or not an account matched, so this never reveals who has an account.
    """
    info = accounts.request_reset(Config.DATABASE, identifier)
    if not info:
        return mailer.mode()
    subject, body = mailer.reset_message(info["full_name"] or info["username"], info["code"], info["minutes"])
    try:
        return mailer.send(info["email"], subject, body)
    except mailer.MailError:
        accounts.log(Config.DATABASE, info["username"], "reset_email_failed", "")
        return "failed"


def _forgot_password() -> None:
    with st.expander("Forgot password?"):
        st.caption("Step 1: enter your username or email and we send a one-time code. The code works for "
                   f"{accounts.RESET_MINUTES} minutes.")
        with st.form("forgot_request"):
            ident = st.text_input("Username or email", max_chars=120, key="fp_id")
            ask = st.form_submit_button("Send reset code")
        if ask:
            if not ident.strip():
                st.error("Enter your username or email.")
            else:
                with st.spinner("Sending…"):
                    mode = send_reset_code(ident)
                st.session_state["fp_target"] = ident.strip()
                if mode == "failed":
                    st.error("The email could not be sent. Ask an administrator to reset your password.")
                elif mode == "console":
                    st.info("Email is not set up on this computer, so if the account exists its code was printed in the "
                            "terminal window that runs Streamlit. Copy it from there.")
                else:
                    st.success("If an account matches, a reset code is on its way. Check your inbox and spam folder.")
        st.caption("Step 2: enter the code and choose a new password.")
        with st.form("forgot_finish"):
            ident2 = st.text_input("Username or email", value=st.session_state.get("fp_target", ""), max_chars=120,
                                   key="fp_id2")
            code = st.text_input("Reset code", max_chars=16, key="fp_code")
            new = st.text_input("New password", type="password", max_chars=128, key="fp_pw")
            again = st.text_input("Repeat new password", type="password", max_chars=128, key="fp_pw2")
            done = st.form_submit_button("Set new password", type="primary")
        if done:
            if new != again:
                st.error("The two passwords do not match.")
            else:
                try:
                    accounts.complete_reset(Config.DATABASE, ident2, code, new)
                    st.success("Password updated. Sign in with your new password above.")
                except accounts.AccountError as exc:
                    st.error(str(exc))


def _login_form() -> None:
    st.caption("Sign in to continue.")
    with st.form("login"):
        username = st.text_input("Username", max_chars=32, key="auth_user")
        password = st.text_input("Password", type="password", max_chars=128, key="auth_pw")
        go = st.form_submit_button("Sign in", type="primary")
    if go:
        try:
            sign_in(accounts.authenticate(Config.DATABASE, username, password))
            st.rerun()
        except accounts.AccountError as exc:
            st.error(str(exc))
    _forgot_password()


def _first_run(_container) -> None:
    st.info("Welcome. Create the administrator account to get started. It can add the rest of your team later.")
    with st.form("first_run"):
        full = st.text_input("Full name", max_chars=80, key="setup_name")
        username = st.text_input("Username", max_chars=32, key="setup_user")
        email = st.text_input("Email (used for password reset codes)", max_chars=120, key="setup_email")
        password = st.text_input("Password (8+ characters, an uppercase letter and a number)", type="password",
                                 max_chars=128, key="setup_pw")
        again = st.text_input("Repeat password", type="password", max_chars=128, key="setup_pw2")
        go = st.form_submit_button("Create administrator", type="primary")
    if go:
        if password != again:
            st.error("The two passwords do not match.")
            return
        try:
            accounts.create_user(Config.DATABASE, username, password, "admin", full, actor=username, email=email)
            sign_in(accounts.authenticate(Config.DATABASE, username, password))
            st.rerun()
        except accounts.AccountError as exc:
            st.error(str(exc))


def require(permission: str) -> None:
    """Stop the page with a clear message when the signed-in role lacks a permission."""
    if not accounts.can(role(), permission):
        st.warning(f"Your role ({role()}) cannot do this. Ask an administrator to change your role.")
        st.stop()
