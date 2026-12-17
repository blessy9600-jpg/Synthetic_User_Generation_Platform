"""Send the password-reset email.

* SMTP_HOST set  -> sent through that SMTP server (STARTTLS on port 587, SSL on 465).
* SMTP_HOST empty -> nothing leaves the computer; the message is printed in the terminal that runs Streamlit.
  That is the "console" mode: it lets you demo the full forgot-password flow without any email account.
"""
from __future__ import annotations

import logging
import smtplib
import ssl
import sys
from email.message import EmailMessage

from config import Config

log = logging.getLogger("synthetic_user_platform.mail")


class MailError(RuntimeError):
    """The email could not be sent. The message is safe to show (it never contains passwords or server details)."""


def configured(cfg=Config) -> bool:
    return bool(cfg.SMTP_HOST)


def mode(cfg=Config) -> str:
    return "smtp" if configured(cfg) else "console"


def send(to: str, subject: str, body: str, cfg=Config) -> str:
    """Deliver one plain-text email. Returns 'smtp' or 'console'. Raises MailError when SMTP fails."""
    if not configured(cfg):
        bar = "=" * 64
        print(f"\n{bar}\n[Synthetic User Generation Platform] Email is not set up, so this message is shown here instead.\n"
              f"To: {to or '(no email on file)'}\nSubject: {subject}\n\n{body}\n{bar}\n", file=sys.stderr, flush=True)
        return "console"
    if not to:
        raise MailError("This account has no email address.")
    msg = EmailMessage()
    msg["Subject"], msg["To"] = subject, to
    msg["From"] = cfg.SMTP_FROM or cfg.SMTP_USER or "noreply@synthetic-users.local"
    msg.set_content(body)
    try:
        if cfg.SMTP_PORT == 465:
            server = smtplib.SMTP_SSL(cfg.SMTP_HOST, cfg.SMTP_PORT, timeout=15, context=ssl.create_default_context())
        else:
            server = smtplib.SMTP(cfg.SMTP_HOST, cfg.SMTP_PORT, timeout=15)
        with server:
            if cfg.SMTP_PORT != 465 and cfg.SMTP_TLS:
                server.starttls(context=ssl.create_default_context())
            if cfg.SMTP_USER:
                server.login(cfg.SMTP_USER, cfg.SMTP_PASSWORD)
            server.send_message(msg)
    except Exception as exc:  # noqa: BLE001 - never leak server details or credentials to the screen
        log.warning("SMTP send failed: %s", type(exc).__name__)
        raise MailError("The email could not be sent. Check the SMTP settings in .env, or ask an administrator.") from exc
    return "smtp"


def reset_message(name: str, code: str, minutes: int, app_name: str = Config.APP_NAME) -> tuple[str, str]:
    subject = f"{app_name}: your password reset code"
    body = (f"Hello {name or 'there'},\n\nYour {app_name} reset code is:\n\n    {code}\n\n"
            f"It works for {minutes} minutes and can be used once. Enter it on the sign-in page under "
            "'Forgot password?' with your new password.\n\nIf you did not ask for this, ignore this email. "
            "Your password has not changed.\n")
    return subject, body
