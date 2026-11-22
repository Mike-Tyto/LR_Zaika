from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

import bcrypt
import streamlit as st

DB_PATH = Path(__file__).resolve().parent.parent / "storage" / "users.db"
DB_PATH.parent.mkdir(exist_ok=True, parents=True)

LOGIN_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD = 8


@contextmanager
def _db() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with _db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                login TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                password_hash BLOB NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS user_settings (
                login TEXT PRIMARY KEY,
                settings_json TEXT NOT NULL,
                FOREIGN KEY(login) REFERENCES users(login) ON DELETE CASCADE
            );
            """
        )


def _validate(login: str, email: str, password: str, password2: str) -> list[str]:
    errors: list[str] = []
    if not LOGIN_RE.match(login or ""):
        errors.append("Логин: 3–32 символа, только буквы/цифры/._-")
    if not EMAIL_RE.match(email or ""):
        errors.append("Некорректный e-mail")
    if len(password or "") < MIN_PASSWORD:
        errors.append(f"Пароль: минимум {MIN_PASSWORD} символов")
    if password != password2:
        errors.append("Пароли не совпадают")
    return errors


def register(login: str, email: str, password: str, password2: str) -> tuple[bool, str]:
    errors = _validate(login, email, password, password2)
    if errors:
        return False, "; ".join(errors)
    with _db() as conn:
        if conn.execute("SELECT 1 FROM users WHERE login=?", (login,)).fetchone():
            return False, "Логин уже занят"
        pw_hash = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
        conn.execute(
            "INSERT INTO users(login, email, password_hash, created_at) VALUES(?,?,?,?)",
            (login, email, pw_hash, datetime.now(timezone.utc).isoformat()),
        )
    return True, "Регистрация успешна. Войдите."


def verify(login: str, password: str) -> bool:
    with _db() as conn:
        row = conn.execute(
            "SELECT password_hash FROM users WHERE login=?", (login,)
        ).fetchone()
    if not row:
        return False
    return bcrypt.checkpw(password.encode(), row["password_hash"])


def login_user(login: str) -> None:
    st.session_state["user"] = login


def logout_user() -> None:
    for key in ("user", "settings", "authenticated"):
        st.session_state.pop(key, None)


def is_authenticated() -> bool:
    return bool(st.session_state.get("user"))


def require_auth() -> None:
    if not is_authenticated():
        render_auth_page()
        st.stop()



def render_auth_page() -> None:
    st.title("Вход в систему анализа CVE")
    tab_login, tab_reg = st.tabs(["Вход", "Регистрация"])

    with tab_login:
        with st.form("login_form"):
            login = st.text_input("Логин", key="login_login")
            password = st.text_input("Пароль", type="password", key="login_password")
            submitted = st.form_submit_button("Войти", use_container_width=True)
        if submitted:
            if verify(login, password):
                login_user(login)
                st.success(f"Добро пожаловать, {login}!")
                st.rerun()
            else:
                st.error("Неверный логин или пароль")

    with tab_reg:
        with st.form("reg_form"):
            login = st.text_input("Логин", key="reg_login")
            email = st.text_input("E-mail", key="reg_email")
            pw1 = st.text_input("Пароль", type="password", key="reg_pw1")
            pw2 = st.text_input("Пароль ещё раз", type="password", key="reg_pw2")
            submitted = st.form_submit_button("Зарегистрироваться", use_container_width=True)
        if submitted:
            ok, msg = register(login, email, pw1, pw2)
            (st.success if ok else st.error)(msg)