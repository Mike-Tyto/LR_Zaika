from __future__ import annotations

import json
import sqlite3

import streamlit as st

from modules import auth
from modules.data_loader import YEARS, available_years, facet_values, load_year


DEFAULTS: dict = {
    "years": [],
    "attack_types": [],
    "severities": [],
    "attack_vectors": [],
    "cvss_min": 0.0,
    "cvss_max": 10.0,
    "sectors": [],
    "countries": [],
    "only_exploit_available": False,
    "only_exploited_status": False,
}


def _load_from_db(login: str) -> dict | None:
    with auth._db() as conn:
        row = conn.execute(
            "SELECT settings_json FROM user_settings WHERE login=?", (login,)
        ).fetchone()
    if not row:
        return None
    try:
        return {**DEFAULTS, **json.loads(row["settings_json"])}
    except Exception:
        return None


def _save_to_db(login: str, settings: dict) -> None:
    with auth._db() as conn:
        conn.execute(
            "INSERT INTO user_settings(login, settings_json) VALUES(?,?) "
            "ON CONFLICT(login) DO UPDATE SET settings_json=excluded.settings_json",
            (login, json.dumps(settings, ensure_ascii=False)),
        )


def get_settings() -> dict:
    """Активные настройки: session_state имеет приоритет над БД."""
    if "settings" in st.session_state:
        return st.session_state["settings"]
    login = st.session_state.get("user")
    loaded = _load_from_db(login) if login else None
    st.session_state["settings"] = loaded or dict(DEFAULTS)
    return st.session_state["settings"]


def render_settings_page() -> None:
    auth.require_auth()
    login = st.session_state["user"]
    settings = get_settings()

    st.title("Настройки анализа")
    st.caption(f"Пользователь: **{login}**")

    years_available = available_years()
    if not years_available:
        st.error("В папке data/ нет ни одного CSV. Положите файлы cve_YYYY.csv и обновите.")
        return

    with st.form("settings_form"):
        years = st.multiselect(
            "Годы", options=YEARS, default=settings["years"] or years_available,
            help="Если пусто — будут использованы все доступные годы",
        )

        sample_year = (years or years_available)[0]
        attack_types = st.multiselect(
            "Типы атак", options=facet_values(sample_year, "attack_type"),
            default=settings["attack_types"],
        )
        severities = st.multiselect(
            "Severity", options=["Critical", "High", "Medium", "Low", "None"],
            default=settings["severities"],
        )
        attack_vectors = st.multiselect(
            "Attack vector", options=["Network", "Adjacent", "Local", "Physical"],
            default=settings["attack_vectors"],
        )
        cvss_range = st.slider(
            "CVSS score", 0.0, 10.0,
            (float(settings["cvss_min"]), float(settings["cvss_max"])), step=0.1,
        )
        sectors = st.multiselect(
            "Отрасли-цели", options=facet_values(sample_year, "target_sector"),
            default=settings["sectors"],
        )
        countries = st.multiselect(
            "Страны-атакующие", options=facet_values(sample_year, "attacker_country"),
            default=settings["countries"],
        )

        c1, c2 = st.columns(2)
        with c1:
            only_exploit = st.checkbox(
                "Только exploit_available = Yes",
                value=settings["only_exploit_available"],
            )
        with c2:
            only_exploited = st.checkbox(
                "Только status = Exploited",
                value=settings["only_exploited_status"],
            )

        col_a, col_b, _ = st.columns([1, 1, 2])
        save = col_a.form_submit_button("Сохранить", use_container_width=True)
        reset = col_b.form_submit_button("Сбросить", use_container_width=True)

    if save:
        new_settings = {
            "years": years,
            "attack_types": attack_types,
            "severities": severities,
            "attack_vectors": attack_vectors,
            "cvss_min": cvss_range[0],
            "cvss_max": cvss_range[1],
            "sectors": sectors,
            "countries": countries,
            "only_exploit_available": only_exploit,
            "only_exploited_status": only_exploited,
        }
        st.session_state["settings"] = new_settings
        _save_to_db(login, new_settings)
        st.success("Настройки сохранены")
        st.rerun()

    if reset:
        st.session_state["settings"] = dict(DEFAULTS)
        _save_to_db(login, DEFAULTS)
        st.info("Сброшено к значениям по умолчанию")
        st.rerun()