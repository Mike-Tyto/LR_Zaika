from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
YEARS = list(range(2014, 2027))

REQUIRED_COLUMNS = {
    "cve_id", "date", "attack_type", "vendor", "product",
    "cvss_score", "severity", "attack_vector",
    "access_complexity", "privileges_required", "user_interaction",
    "confidentiality_impact", "integrity_impact", "availability_impact",
    "attacker_country", "target_sector", "affected_hosts",
    "status", "exploit_available",
}


def _csv_path(year: int) -> Path:
    candidates = (
        f"cyberattacks_cve_{year}.csv",
        f"cve_{year}.csv",
        f"{year}.csv",
        f"CVE-{year}.csv",
    )
    for name in candidates:
        p = DATA_DIR / name
        if p.exists():
            return p
    return DATA_DIR / f"cyberattacks_cve_{year}.csv"


@st.cache_data(show_spinner=False)
def load_year(year: int) -> tuple[pd.DataFrame, str | None]:
    path = _csv_path(year)
    if not path.exists():
        return pd.DataFrame(), f"Файл за {year} год не найден: {path.name}"
    try:
        df = pd.read_csv(path)
    except Exception as exc:
        return pd.DataFrame(), f"Не удалось прочитать {path.name}: {exc}"

    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        return pd.DataFrame(), f"{path.name}: нет колонок {sorted(missing)}"

    # Приведение типов — мягко, чтобы не падать на «грязных» данных
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["cvss_score"] = pd.to_numeric(df["cvss_score"], errors="coerce")
    df["affected_hosts"] = pd.to_numeric(df["affected_hosts"], errors="coerce").fillna(0).astype(int)
    df["year"] = year
    df["severity"] = df["severity"].astype(str).str.strip().str.title()
    df["attack_vector"] = df["attack_vector"].astype(str).str.strip().str.title()
    df["exploit_available"] = df["exploit_available"].astype(str).str.strip().str.title()
    df["status"] = df["status"].astype(str).str.strip()
    return df, None


@st.cache_data(show_spinner=False)
def load_years(years: tuple[int, ...]) -> tuple[pd.DataFrame, list[str]]:
    frames: list[pd.DataFrame] = []
    errors: list[str] = []
    for y in years:
        df, err = load_year(y)
        if err:
            errors.append(err)
        elif not df.empty:
            frames.append(df)
    if not frames:
        return pd.DataFrame(), errors
    return pd.concat(frames, ignore_index=True), errors


@st.cache_data(show_spinner=False)
def available_years() -> list[int]:
    return [y for y in YEARS if _csv_path(y).exists()]


@st.cache_data(show_spinner=False)
def facet_values(year: int, column: str) -> list[str]:
    df, err = load_year(year)
    if err or df.empty:
        return []
    return sorted(df[column].dropna().astype(str).unique().tolist())