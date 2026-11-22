from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from modules import auth
from modules.data_loader import YEARS, load_years
from modules.filters import apply_filters, humanize_filters
from modules.settings import get_settings


def _kpi_cards(df: pd.DataFrame) -> None:
    total = len(df)
    avg_cvss = df["cvss_score"].mean() if total else 0
    critical = int((df["severity"] == "Critical").sum())
    hosts = int(df["affected_hosts"].sum())
    exploited = int((df["status"].str.lower() == "exploited").sum())

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Инцидентов", f"{total:,}")
    c2.metric("Средний CVSS", f"{avg_cvss:.2f}" if total else "—")
    c3.metric("Critical", f"{critical:,}")
    c4.metric("Затронуто узлов", f"{hosts:,}")
    c5.metric("Exploited", f"{exploited:,}")


def _timeline(df: pd.DataFrame) -> None:
    if df.empty or df["date"].isna().all():
        st.info("Нет данных для графика динамики")
        return
    tmp = df.dropna(subset=["date"]).copy()
    tmp["period"] = tmp["date"].dt.to_period("M").dt.to_timestamp()
    agg = tmp.groupby("period").size().reset_index(name="count")
    fig = px.line(agg, x="period", y="count", markers=True,
                  title="Динамика числа уязвимостей по месяцам")
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig, use_container_width=True)


def _attack_types(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Нет данных по типам атак")
        return
    agg = df["attack_type"].value_counts().reset_index()
    agg.columns = ["attack_type", "count"]
    fig = px.bar(agg, x="attack_type", y="count", title="Распределение по типам атак")
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig, use_container_width=True)


def _top_vendors(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Нет данных по вендорам")
        return
    agg = df["vendor"].value_counts().head(10).reset_index()
    agg.columns = ["vendor", "count"]
    fig = px.bar(agg, x="count", y="vendor", orientation="h",
                 title="Топ-10 вендоров по числу уязвимостей")
    fig.update_layout(height=400, margin=dict(l=10, r=10, t=50, b=10),
                      yaxis={"categoryorder": "total ascending"})
    st.plotly_chart(fig, use_container_width=True)


def _heatmap(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Нет данных для тепловой карты")
        return
    pivot = (df.groupby(["attack_type", "target_sector"]).size()
               .reset_index(name="count"))
    if pivot.empty:
        st.info("Недостаточно данных для тепловой карты")
        return
    fig = px.density_heatmap(
        pivot, x="target_sector", y="attack_type", z="count",
        title="Тепловая карта: тип атаки × отрасль-цель",
    )
    fig.update_layout(height=420, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig, use_container_width=True)


def _severity_pie(df: pd.DataFrame) -> None:
    if df.empty:
        return
    agg = df["severity"].value_counts().reset_index()
    agg.columns = ["severity", "count"]
    fig = px.pie(agg, names="severity", values="count",
                 title="Распределение по severity",
                 color="severity",
                 color_discrete_map={
                     "Critical": "#dc2626", "High": "#f97316",
                     "Medium": "#facc15", "Low": "#22c55e", "None": "#94a3b8",
                 })
    fig.update_layout(height=380, margin=dict(l=10, r=10, t=50, b=10))
    st.plotly_chart(fig, use_container_width=True)


def render_analytics_page() -> None:
    auth.require_auth()
    s = get_settings()

    st.title("Анализ CVE-инцидентов")

    years = tuple(sorted(s.get("years") or YEARS))
    df_all, errors = load_years(years)

    for err in errors:
        st.warning(err)

    if df_all.empty:
        st.error("Нет загруженных данных. Проверьте папку `data/` и настройки.")
        return

    df = apply_filters(df_all, s)

    with st.expander("Активные фильтры", expanded=False):
        st.caption(humanize_filters(s))
        st.write(f"Строк после фильтрации: **{len(df):,}** из **{len(df_all):,}**")

    _kpi_cards(df)

    if df.empty:
        st.warning("По выбранным фильтрам ничего не найдено. Измените настройки.")
        return

    st.subheader("Отфильтрованные данные")
    show_cols = [
        "cve_id", "date", "attack_type", "vendor", "product",
        "cvss_score", "severity", "attack_vector", "target_sector",
        "attacker_country", "affected_hosts", "status", "exploit_available",
    ]
    st.dataframe(
        df[[c for c in show_cols if c in df.columns]],
        use_container_width=True, height=320,
    )

    csv_bytes = df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        "Скачать отфильтрованные данные (CSV)",
        data=csv_bytes, file_name="cve_filtered.csv", mime="text/csv",
    )

    st.subheader("Визуализации")
    tab1, tab2, tab3, tab4 = st.tabs(
        ["Динамика", "Типы атак", "Топ-вендоры", "Тепловая карта"]
    )
    with tab1:
        _timeline(df)
    with tab2:
        col1, col2 = st.columns(2)
        with col1:
            _attack_types(df)
        with col2:
            _severity_pie(df)
    with tab3:
        _top_vendors(df)
    with tab4:
        _heatmap(df)