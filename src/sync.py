"""Session state initialization and hybrid auto-sync logic for GitHub Gist."""
from __future__ import annotations

import time
from typing import Any

import streamlit as st

from src.gist_store import is_gist_configured, save_profile_to_gist
from src.progress import empty_progress

AUTO_SAVE_THRESHOLD = 5


def init_session_state() -> None:
    """Ensure all core session keys exist."""
    defaults: dict[str, Any] = {
        "prog": empty_progress(),
        "profile_slug": None,
        "profile_name": None,
        "pin_hash": None,
        "dirty_count": 0,
        "last_sync_ts": None,
        "last_sync_err": None,
        "nav_page": "Tổng quan",
        "pending_nav": None,
        "dark_mode": False,
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


def get_prog() -> dict[str, Any]:
    init_session_state()
    return st.session_state["prog"]


def is_logged_in() -> bool:
    return bool(st.session_state.get("profile_slug") and st.session_state.get("pin_hash"))


def sync_now() -> tuple[bool, str]:
    """Force an immediate save of the active profile to Gist."""
    if not is_logged_in():
        return False, "Đang ở chế độ khách — chưa đăng nhập hồ sơ."
    if not is_gist_configured():
        return False, "Chưa cấu hình GitHub Gist trong Streamlit Secrets."

    ok, msg = save_profile_to_gist(
        slug=st.session_state["profile_slug"],
        display_name=st.session_state["profile_name"] or st.session_state["profile_slug"],
        pin_hash=st.session_state["pin_hash"],
        prog=st.session_state["prog"],
    )
    if ok:
        st.session_state["dirty_count"] = 0
        st.session_state["last_sync_ts"] = time.time()
        st.session_state["last_sync_err"] = None
    else:
        st.session_state["last_sync_err"] = msg
    return ok, msg


def mark_dirty(step: int = 1, force: bool = False) -> bool:
    """Record unsaved changes and auto-sync to Gist on force or every 5 answers."""
    init_session_state()
    st.session_state["dirty_count"] = int(st.session_state.get("dirty_count", 0)) + step
    if not is_logged_in() or not is_gist_configured():
        return False
    if force or st.session_state["dirty_count"] >= AUTO_SAVE_THRESHOLD:
        ok, _ = sync_now()
        return ok
    return False


def logout_profile(reset_progress: bool = False) -> None:
    """Clear active Gist profile from session."""
    st.session_state["profile_slug"] = None
    st.session_state["profile_name"] = None
    st.session_state["pin_hash"] = None
    st.session_state["dirty_count"] = 0
    st.session_state["last_sync_ts"] = None
    st.session_state["last_sync_err"] = None
    if reset_progress:
        st.session_state["prog"] = empty_progress()


def navigate_to(page_label: str) -> None:
    """Schedule a safe navigation switch on the next rerun."""
    st.session_state["pending_nav"] = page_label
    st.rerun()
