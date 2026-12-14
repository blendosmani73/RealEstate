"""Ruajtje e JWT në cookie të shfletuesit (mbetet i kyçur pas refresh)."""

from __future__ import annotations

import datetime

import extra_streamlit_components as stx
import streamlit as st

COOKIE_NAME = "re_access_token"
COOKIE_DAYS = 7
_MANAGER_KEY = "re_cookie_manager_instance"


def cookie_manager() -> stx.CookieManager:
    """Një instancë për sesion — jo @st.cache_resource (CookieManager është widget)."""
    if _MANAGER_KEY not in st.session_state:
        st.session_state[_MANAGER_KEY] = stx.CookieManager(key="re_cookie_manager")
    return st.session_state[_MANAGER_KEY]


def save_auth_token(token: str) -> None:
    expires = datetime.datetime.now() + datetime.timedelta(days=COOKIE_DAYS)
    cookie_manager().set(
        COOKIE_NAME,
        token,
        expires_at=expires,
        key=f"set_{COOKIE_NAME}",
    )


def clear_auth_token() -> None:
    cookie_manager().delete(COOKIE_NAME, key=f"del_{COOKIE_NAME}")


def bootstrap_cookies() -> None:
    """Render i parë i CookieManager — një rerun ngarkon cookie-t nga shfletuesi."""
    if st.session_state.get("_re_cookies_ready"):
        return
    cookie_manager().get_all()
    st.session_state["_re_cookies_ready"] = True
    st.rerun()


def restore_session_from_cookie(validate_token) -> None:
    if st.session_state.get("token"):
        return
    if st.session_state.get("_re_auth_restore_attempted"):
        return
    st.session_state["_re_auth_restore_attempted"] = True
    token = cookie_manager().get(COOKIE_NAME)
    if not token:
        return
    try:
        profile = validate_token(token)
    except Exception:
        clear_auth_token()
        return
    st.session_state.token = token
    st.session_state.email = profile.get("email")
    st.session_state.role = profile.get("role")
    st.session_state.user_id = profile.get("id")
    st.rerun()
