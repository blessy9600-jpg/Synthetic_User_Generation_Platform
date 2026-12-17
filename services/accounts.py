"""User accounts, roles, sign-in and the audit log.

* Passwords are stored as PBKDF2-HMAC-SHA256 hashes with a random salt (never in plain text).
* Roles: admin (everything), analyst (create, edit, delete reports), viewer (read only).
* Five failed sign-ins for a user within five minutes lock that user for five minutes.
* Forgot password: a one-time code (stored only as a hash) is sent to the account's email. It works for 15 minutes
  and allows 5 guesses. The answer never reveals whether an account exists.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import re
import secrets
from datetime import datetime, timedelta, timezone

from services.store import connect, now

ROLES = ("admin", "analyst", "viewer")
ITERATIONS = 200_000
MAX_FAILS, WINDOW_MINUTES = 5, 5
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")
RESET_MINUTES, RESET_ATTEMPTS, RESET_COOLDOWN_SECONDS = 15, 5, 60
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O/1/I so codes are easy to read out

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    username TEXT PRIMARY KEY, full_name TEXT NOT NULL DEFAULT '', role TEXT NOT NULL,
    salt BLOB NOT NULL, hash BLOB NOT NULL, active INTEGER NOT NULL DEFAULT 1, created_at TEXT NOT NULL,
    last_login TEXT, email TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS password_resets (
    username TEXT PRIMARY KEY, salt BLOB NOT NULL, code_hash BLOB NOT NULL, expires_at TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, username TEXT NOT NULL, action TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit_log(ts DESC);
CREATE TABLE IF NOT EXISTS user_prefs (
    username TEXT PRIMARY KEY, theme TEXT NOT NULL DEFAULT ''
);
"""


class AccountError(ValueError):
    """A problem the user can fix (shown as a normal message)."""


def init(db_path) -> None:
    with connect(db_path) as c:
        c.executescript(SCHEMA)
        if "email" not in {r["name"] for r in c.execute("PRAGMA table_info(accounts)")}:  # database from an older version
            c.execute("ALTER TABLE accounts ADD COLUMN email TEXT NOT NULL DEFAULT ''")


def _hash(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)


def check_password_rules(password: str) -> None:
    if len(password) < 8:
        raise AccountError("Password must be at least 8 characters.")
    if password.lower() == password or not re.search(r"\d", password):
        raise AccountError("Password needs an uppercase letter and a number.")


def normalise_email(email: str) -> str:
    """Lower-case a valid address, or return '' when none was given. Raises AccountError for a bad one."""
    email = (email or "").strip().lower()
    if not email:
        return ""
    if len(email) > 120 or not EMAIL_RE.match(email):
        raise AccountError("That email address does not look right.")
    return email


def _email_taken(c, email: str, except_user: str = "") -> bool:
    return bool(email) and c.execute("SELECT 1 FROM accounts WHERE lower(email) = ? AND lower(username) != lower(?)",
                                     (email, except_user)).fetchone() is not None


def has_users(db_path) -> bool:
    init(db_path)
    with connect(db_path) as c:
        return c.execute("SELECT COUNT(*) FROM accounts").fetchone()[0] > 0


def create_user(db_path, username: str, password: str, role: str = "analyst", full_name: str = "",
                actor: str = "system", email: str = "") -> None:
    init(db_path)
    username = username.strip()
    email = normalise_email(email)
    if not USERNAME_RE.match(username):
        raise AccountError("Username must be 3-32 letters, numbers, dots, dashes or underscores.")
    if role not in ROLES:
        raise AccountError("Unknown role.")
    check_password_rules(password)
    salt = os.urandom(16)
    with connect(db_path) as c:
        if c.execute("SELECT 1 FROM accounts WHERE lower(username) = lower(?)", (username,)).fetchone():
            raise AccountError("That username is already taken.")
        if _email_taken(c, email):
            raise AccountError("That email is already used by another account.")
        c.execute("INSERT INTO accounts (username, full_name, role, salt, hash, created_at, email) VALUES (?,?,?,?,?,?,?)",
                  (username, full_name.strip()[:80], role, salt, _hash(password, salt), now(), email))
    log(db_path, actor, "user_created", f"{username} ({role})")


def _recent_failures(c, username: str) -> int:
    """Failed sign-ins inside the window. A successful password reset by email code clears the earlier ones."""
    since = (datetime.now(timezone.utc) - timedelta(minutes=WINDOW_MINUTES)).isoformat(timespec="seconds")
    last_reset = c.execute("SELECT MAX(ts) FROM audit_log WHERE username = ? AND action = 'password_reset_by_code'",
                           (username,)).fetchone()[0]
    if last_reset and last_reset >= since:
        return c.execute("SELECT COUNT(*) FROM audit_log WHERE username = ? AND action = 'login_failed' AND ts > ?",
                         (username, last_reset)).fetchone()[0]
    return c.execute("SELECT COUNT(*) FROM audit_log WHERE username = ? AND action = 'login_failed' AND ts >= ?",
                     (username, since)).fetchone()[0]


def authenticate(db_path, username: str, password: str) -> dict:
    """Return the account (without secrets) or raise AccountError with a message that never reveals which part was wrong."""
    init(db_path)
    username = username.strip()
    error = None
    with connect(db_path) as c:
        if _recent_failures(c, username) >= MAX_FAILS:
            error = f"Too many failed attempts. Try again in {WINDOW_MINUTES} minutes."
        else:
            row = c.execute("SELECT * FROM accounts WHERE lower(username) = lower(?)", (username,)).fetchone()
            salt = row["salt"] if row else b"\0" * 16  # same work whether or not the user exists
            ok = hmac.compare_digest(_hash(password, salt), row["hash"] if row else b"\0" * 32)
            if row and ok and row["active"]:
                c.execute("UPDATE accounts SET last_login = ? WHERE username = ?", (now(), row["username"]))
            else:
                c.execute("INSERT INTO audit_log (ts, username, action, detail) VALUES (?,?,?,?)",
                          (now(), username[:32], "login_failed", ""))
                error = "Wrong username or password, or the account is disabled."
    if error:  # raised after the with-block so the failed attempt is committed
        raise AccountError(error)
    log(db_path, row["username"], "login", "")
    return {"username": row["username"], "full_name": row["full_name"], "role": row["role"]}


def list_users(db_path) -> list[dict]:
    init(db_path)
    with connect(db_path) as c:
        return [dict(r) for r in c.execute(
            "SELECT username, full_name, role, active, created_at, last_login, email FROM accounts ORDER BY created_at")]


def get_user(db_path, username: str) -> dict | None:
    init(db_path)
    with connect(db_path) as c:
        row = c.execute("SELECT username, full_name, role, active, email FROM accounts WHERE lower(username) = lower(?)",
                        (username.strip(),)).fetchone()
    return dict(row) if row else None


def get_theme(db_path, username: str) -> str:
    """The colour theme this user chose last time ('' if none)."""
    init(db_path)
    with connect(db_path) as c:
        row = c.execute("SELECT theme FROM user_prefs WHERE username = ?", (username,)).fetchone()
    return row["theme"] if row else ""


def set_theme(db_path, username: str, theme: str) -> None:
    init(db_path)
    with connect(db_path) as c:
        c.execute("INSERT INTO user_prefs (username, theme) VALUES (?, ?) "
                  "ON CONFLICT(username) DO UPDATE SET theme = excluded.theme", (username, theme))


def set_email(db_path, username: str, email: str, actor: str) -> None:
    email = normalise_email(email)
    with connect(db_path) as c:
        if not c.execute("SELECT 1 FROM accounts WHERE username = ?", (username,)).fetchone():
            raise AccountError("No such user.")
        if _email_taken(c, email, username):
            raise AccountError("That email is already used by another account.")
        c.execute("UPDATE accounts SET email = ? WHERE username = ?", (email, username))
    log(db_path, actor, "email_changed", username)


def change_email(db_path, username: str, password: str, email: str) -> None:
    """Users prove who they are with their password before changing the address that receives reset codes."""
    authenticate(db_path, username, password)
    set_email(db_path, username, email, username)


def _admins(c) -> int:
    return c.execute("SELECT COUNT(*) FROM accounts WHERE role = 'admin' AND active = 1").fetchone()[0]


def set_role(db_path, username: str, role: str, actor: str) -> None:
    if role not in ROLES:
        raise AccountError("Unknown role.")
    with connect(db_path) as c:
        row = c.execute("SELECT role, active FROM accounts WHERE username = ?", (username,)).fetchone()
        if not row:
            raise AccountError("No such user.")
        if row["role"] == "admin" and row["active"] and role != "admin" and _admins(c) <= 1:
            raise AccountError("There must be at least one active admin.")
        c.execute("UPDATE accounts SET role = ? WHERE username = ?", (role, username))
    log(db_path, actor, "role_changed", f"{username} -> {role}")


def set_active(db_path, username: str, active: bool, actor: str) -> None:
    with connect(db_path) as c:
        row = c.execute("SELECT role, active FROM accounts WHERE username = ?", (username,)).fetchone()
        if not row:
            raise AccountError("No such user.")
        if row["role"] == "admin" and row["active"] and not active and _admins(c) <= 1:
            raise AccountError("There must be at least one active admin.")
        c.execute("UPDATE accounts SET active = ? WHERE username = ?", (1 if active else 0, username))
    log(db_path, actor, "user_enabled" if active else "user_disabled", username)


def change_password(db_path, username: str, old: str, new: str) -> None:
    authenticate(db_path, username, old)
    check_password_rules(new)
    salt = os.urandom(16)
    with connect(db_path) as c:
        c.execute("UPDATE accounts SET salt = ?, hash = ? WHERE username = ?", (salt, _hash(new, salt), username))
    log(db_path, username, "password_changed", "")


def reset_password(db_path, username: str, new: str, actor: str) -> None:
    check_password_rules(new)
    salt = os.urandom(16)
    with connect(db_path) as c:
        if not c.execute("SELECT 1 FROM accounts WHERE username = ?", (username,)).fetchone():
            raise AccountError("No such user.")
        c.execute("UPDATE accounts SET salt = ?, hash = ? WHERE username = ?", (salt, _hash(new, salt), username))
    log(db_path, actor, "password_reset", username)


# ---- forgot password
def _find_active(c, identifier: str):
    ident = (identifier or "").strip()[:120]
    if not ident:
        return None
    return c.execute("SELECT * FROM accounts WHERE active = 1 AND (lower(username) = lower(?) OR "
                     "(email != '' AND lower(email) = lower(?)))", (ident, ident)).fetchone()


def request_reset(db_path, identifier: str) -> dict | None:
    """Create a one-time reset code for an active account named by username or email.

    Returns {username, email, full_name, code, minutes} for the caller to deliver, or None when there is no such
    account or a code was just sent. The caller must show the same message either way.
    """
    init(db_path)
    with connect(db_path) as c:
        row = _find_active(c, identifier)
        if not row:
            return None
        old = c.execute("SELECT created_at FROM password_resets WHERE username = ?", (row["username"],)).fetchone()
        if old and (datetime.now(timezone.utc) - datetime.fromisoformat(old["created_at"])).total_seconds() < RESET_COOLDOWN_SECONDS:
            return None
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(8))
        salt = os.urandom(16)
        expires = (datetime.now(timezone.utc) + timedelta(minutes=RESET_MINUTES)).isoformat(timespec="seconds")
        c.execute("INSERT OR REPLACE INTO password_resets (username, salt, code_hash, expires_at, attempts, created_at) "
                  "VALUES (?,?,?,?,0,?)", (row["username"], salt, _hash(code, salt), expires, now()))
        info = {"username": row["username"], "email": row["email"], "full_name": row["full_name"], "code": code,
                "minutes": RESET_MINUTES}
    log(db_path, info["username"], "reset_requested", "")
    return info


def _normal_code(code: str) -> str:
    return re.sub(r"[\s-]+", "", (code or "")).upper()


def complete_reset(db_path, identifier: str, code: str, new_password: str) -> None:
    """Set a new password using a code from request_reset. One generic error covers every failure."""
    generic = "That code is not valid or has expired. Ask for a new one."
    check_password_rules(new_password)  # tells nothing about the code, so it does not use up a guess
    init(db_path)
    error, username = None, None
    with connect(db_path) as c:
        row = _find_active(c, identifier)
        reset = c.execute("SELECT * FROM password_resets WHERE username = ?", (row["username"],)).fetchone() if row else None
        if not row or not reset:
            error = generic
        elif reset["attempts"] >= RESET_ATTEMPTS or datetime.fromisoformat(reset["expires_at"]) < datetime.now(timezone.utc):
            c.execute("DELETE FROM password_resets WHERE username = ?", (row["username"],))
            error = generic
        elif not hmac.compare_digest(_hash(_normal_code(code), reset["salt"]), reset["code_hash"]):
            if reset["attempts"] + 1 >= RESET_ATTEMPTS:
                c.execute("DELETE FROM password_resets WHERE username = ?", (row["username"],))
            else:
                c.execute("UPDATE password_resets SET attempts = attempts + 1 WHERE username = ?", (row["username"],))
            error = generic
        else:
            salt = os.urandom(16)
            c.execute("UPDATE accounts SET salt = ?, hash = ? WHERE username = ?",
                      (salt, _hash(new_password, salt), row["username"]))
            c.execute("DELETE FROM password_resets WHERE username = ?", (row["username"],))
            username = row["username"]
    if error:  # raised after the with-block so a wrong guess is counted
        raise AccountError(error)
    log(db_path, username, "password_reset_by_code", "")


# ---- audit log
def log(db_path, username: str, action: str, detail: str = "") -> None:
    """Record who did what. Never raises: logging must not break the app."""
    try:
        init(db_path)
        with connect(db_path) as c:
            c.execute("INSERT INTO audit_log (ts, username, action, detail) VALUES (?,?,?,?)",
                      (now(), str(username)[:32], str(action)[:40], str(detail)[:300]))
    except Exception:  # noqa: BLE001
        pass


def audit(db_path, limit: int = 300, username: str = "", action: str = "") -> list[dict]:
    init(db_path)
    sql, args = "SELECT ts, username, action, detail FROM audit_log WHERE 1=1", []
    if username:
        sql += " AND username = ?"
        args.append(username)
    if action:
        sql += " AND action = ?"
        args.append(action)
    with connect(db_path) as c:
        return [dict(r) for r in c.execute(sql + " ORDER BY id DESC LIMIT ?", (*args, int(limit)))]


def can(role: str, permission: str) -> bool:
    """permission: 'view', 'create' (run analyses), 'delete', 'admin'."""
    return permission in {"viewer": {"view"}, "analyst": {"view", "create", "delete"},
                          "admin": {"view", "create", "delete", "admin"}}.get(role, set())
