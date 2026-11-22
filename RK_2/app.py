from __future__ import annotations

import streamlit as st

from modules import auth
from modules.analytics import render_analytics_page
from modules.settings import render_settings_page

st.set_page_config(
    page_title="CVE Analytics",
    layout="wide",
    initial_sidebar_state="expanded",
)

auth.init_db()

if "user" not in st.session_state:
    st.session_state["user"] = None

def _logout() -> None:
    auth.logout_user()
    st.rerun()

if not auth.is_authenticated():
    auth.render_auth_page()
    st.stop()

with st.sidebar:
    st.success(f"Вы вошли как **{st.session_state['user']}**")
    st.button("Выйти", on_click=_logout, use_container_width=True)
    st.divider()

page_settings = st.Page(
    render_settings_page, title="Настройки", url_path="settings",
)
page_analytics = st.Page(
    render_analytics_page, title="Аналитика", url_path="analytics", default=True,
)

nav = st.navigation([page_analytics, page_settings])
nav.run()