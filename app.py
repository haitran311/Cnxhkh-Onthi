"""Ôn thi CNXHKH (SP1035) — Native Streamlit App with Multi-Profile GitHub Gist Sync."""
from __future__ import annotations

import json
import time
from datetime import datetime
from typing import Any

import streamlit as st

from src.data_loader import load_data
from src.gist_store import (
    is_gist_configured,
    login_or_create_profile,
    reload_profile_from_gist,
)
from src.progress import normalize_progress, strip_auth_metadata, today_key
from src.sync import get_prog, init_session_state, is_logged_in, logout_profile, mark_dirty, sync_now
from src.theme import get_theme_css, svg_icon
from src.views.exam import render_exam
from src.views.home import render_home
from src.views.practice import render_practice
from src.views.review import render_review
from src.views.search import render_search
from src.views.theory import render_theory

st.set_page_config(
    page_title="Ôn thi CNXHKH · SP1035",
    page_icon=":material/menu_book:",
    layout="wide",
    initial_sidebar_state="expanded",
)

NAV_ITEMS = ["Tổng quan", "Luyện tập", "Ôn lại", "Thi thử", "Lý thuyết", "Tra cứu"]


def _fmt_sync_time(ts: float | None) -> str:
    if not ts:
        return "Chưa đồng bộ lần nào"
    return datetime.fromtimestamp(ts).strftime("%H:%M:%S")


def _render_sidebar(data: dict[str, Any]) -> str:
    prog = get_prog()
    valid_ids: set[str] = data["_valid_ids"]
    n_wrong = len([q for q in prog.get("wrong", []) if q in valid_ids])
    n_bm = len([q for q in prog.get("bm", []) if q in valid_ids])

    # Apply programmatic navigation before instantiating st.radio
    pending = st.session_state.get("pending_nav")
    if pending in NAV_ITEMS:
        st.session_state["nav_page"] = pending
        st.session_state["pending_nav"] = None

    with st.sidebar:
        st.markdown(
            f"""
            <div class="cnxh-brand">
                <span class="cnxh-brand-mark">{svg_icon("book", 20)}</span>
                <div>
                    <div class="cnxh-brand-title">Ôn thi CNXHKH</div>
                    <div class="cnxh-brand-sub">{data['meta'].get('course', 'SP1035')} · {len(data.get('qs', []))} câu hỏi</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.toggle("Chế độ tối (Night mode)", key="dark_mode")

        selected = st.radio(
            "Điều hướng",
            options=NAV_ITEMS,
            key="nav_page",
            label_visibility="collapsed",
        )
        if n_wrong or n_bm:
            st.caption(f"Cần ôn lại: **{n_wrong}** sai · **{n_bm}** đánh dấu")

        st.divider()
        st.markdown("### Hồ sơ & đồng bộ Gist")

        gist_ready = is_gist_configured()
        if is_logged_in():
            p_name = st.session_state.get("profile_name") or st.session_state.get("profile_slug")
            dirty = int(st.session_state.get("dirty_count", 0))
            last_err = st.session_state.get("last_sync_err")
            last_ts = st.session_state.get("last_sync_ts")

            st.success(f"Hồ sơ: **{p_name}**")
            if last_err:
                st.error(f"Lỗi đồng bộ: {last_err}")
            elif dirty == 0:
                st.caption(f"Đã đồng bộ · lần cuối {_fmt_sync_time(last_ts)}")
            else:
                st.caption(f"Chưa lưu {dirty} thay đổi (tự động lưu mỗi 5 câu)")

            c1, c2 = st.columns(2)
            with c1:
                if st.button("Lưu ngay", use_container_width=True, key="sb_save_now"):
                    ok, msg = sync_now()
                    if ok:
                        st.toast(msg)
                    else:
                        st.error(msg)
                    st.rerun()
            with c2:
                if st.button("Tải lại", use_container_width=True, key="sb_reload"):
                    ok, msg, reloaded = reload_profile_from_gist(
                        st.session_state["profile_slug"],
                        st.session_state["pin_hash"],
                        valid_ids,
                    )
                    if ok and reloaded is not None:
                        st.session_state["prog"] = reloaded
                        st.session_state["dirty_count"] = 0
                        st.session_state["last_sync_ts"] = time.time()
                        st.session_state["last_sync_err"] = None
                        st.toast(msg)
                        st.rerun()
                    else:
                        st.error(msg)

            if st.button("Đăng xuất hồ sơ", use_container_width=True, key="sb_logout"):
                logout_profile(reset_progress=False)
                st.toast("Đã chuyển về chế độ khách.")
                st.rerun()
        else:
            st.caption("Đang ở **chế độ khách** (lưu tạm trong phiên).")
            if gist_ready:
                with st.form("gist_login_form", clear_on_submit=False):
                    in_name = st.text_input("Tên hồ sơ", placeholder="vd: membau", key="sb_in_name")
                    in_pin = st.text_input("Mã PIN (4–8 ký tự)", type="password", key="sb_in_pin")
                    submitted = st.form_submit_button("Đăng nhập / Tạo hồ sơ", type="primary", use_container_width=True)
                    if submitted:
                        ok, msg, loaded_prog, _created, slug, pin_hash = login_or_create_profile(
                            in_name, in_pin, valid_ids, current_guest_prog=prog
                        )
                        if ok and loaded_prog is not None:
                            st.session_state["prog"] = loaded_prog
                            st.session_state["profile_slug"] = slug
                            st.session_state["profile_name"] = in_name.strip()
                            st.session_state["pin_hash"] = pin_hash
                            st.session_state["dirty_count"] = 0
                            st.session_state["last_sync_ts"] = time.time()
                            st.session_state["last_sync_err"] = None
                            st.toast(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                st.caption("Hồ sơ mới sẽ giữ lại tiến độ bạn vừa luyện ở chế độ khách.")
            else:
                st.info(
                    "Chưa cấu hình `GITHUB_TOKEN` & `GIST_ID` trong Secrets. "
                    "App vẫn hoạt động đầy đủ ở chế độ khách (xem `DEPLOY_STREAMLIT.md` để bật đồng bộ Gist)."
                )

        # JSON backup & restore (compatible with original static web app)
        with st.expander("Sao lưu / Khôi phục JSON"):
            export_bytes = json.dumps(strip_auth_metadata(prog), ensure_ascii=False, indent=2).encode("utf-8")
            st.download_button(
                "Xuất file tiến độ (.json)",
                data=export_bytes,
                file_name=f"cnxh_tiendo_{today_key()}.json",
                mime="application/json",
                use_container_width=True,
                key="sb_export_json",
            )
            uploaded = st.file_uploader(
                "Nhập file JSON tiến độ",
                type=["json"],
                key="sb_import_json",
            )
            if uploaded is not None:
                file_token = f"{uploaded.name}:{uploaded.size}"
                if st.session_state.get("_last_imported_token") != file_token:
                    try:
                        raw = json.loads(uploaded.getvalue().decode("utf-8"))
                        if not isinstance(raw, dict) or "st" not in raw:
                            st.error("File JSON không đúng định dạng tiến độ CNXHKH.")
                        else:
                            st.session_state["prog"] = normalize_progress(raw, valid_ids)
                            st.session_state["_last_imported_token"] = file_token
                            mark_dirty(step=1, force=True)
                            st.success("Đã khôi phục tiến độ từ file JSON.")
                            st.rerun()
                    except Exception:
                        st.error("Không đọc được file JSON.")

    return selected


def main() -> None:
    init_session_state()

    try:
        data = load_data()
    except Exception as exc:
        st.error(f"Không tải được dữ liệu từ `data.js`: {exc}")
        st.stop()

    page = _render_sidebar(data)
    st.markdown(get_theme_css(bool(st.session_state.get("dark_mode"))), unsafe_allow_html=True)

    if page == "Tổng quan":
        render_home(data)
    elif page == "Luyện tập":
        render_practice(data)
    elif page == "Ôn lại":
        render_review(data)
    elif page == "Thi thử":
        render_exam(data)
    elif page == "Lý thuyết":
        render_theory(data)
    elif page == "Tra cứu":
        render_search(data)


if __name__ == "__main__":
    main()
