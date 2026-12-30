"""Tổng quan (Home) view."""
from __future__ import annotations

import html
from typing import Any

import streamlit as st

from src.data_loader import get_core_questions, level_badge
from src.progress import empty_progress, today_key
from src.sync import get_prog, mark_dirty, navigate_to
from src.theme import svg_icon


def _render_metric_card(label: str, value: str, sub: str = "") -> str:
    sub_html = f'<div class="cnxh-metric-sub">{html.escape(sub)}</div>' if sub else ""
    return (
        '<div class="cnxh-metric">'
        f'<div class="cnxh-metric-label">{html.escape(label)}</div>'
        f'<div class="cnxh-metric-val">{html.escape(value)}</div>'
        f"{sub_html}"
        "</div>"
    )


def render_home(data: dict[str, Any]) -> None:
    meta = data.get("meta", {})
    qs = data.get("qs", [])
    core_qs = get_core_questions(qs)
    chapters = data.get("chapters", [])
    prog = get_prog()

    st_map = prog.get("st", {})
    wrong_set = set(prog.get("wrong", []))
    mast_set = set(prog.get("mast", []))
    bm_set = set(prog.get("bm", []))
    daily = prog.get("daily") or {}
    daily_n = int(daily.get("n", 0)) if daily.get("day") == today_key() else 0

    total_all = len(qs)
    total_core = len(core_qs)
    done_all = sum(1 for q in qs if q["id"] in st_map)
    done_core = sum(1 for q in core_qs if q["id"] in st_map)

    attempts = sum(int(v[0]) for v in st_map.values() if isinstance(v, (list, tuple)) and len(v) >= 2)
    correct_sum = sum(int(v[1]) for v in st_map.values() if isinstance(v, (list, tuple)) and len(v) >= 2)
    acc = (correct_sum / attempts * 100) if attempts else 0.0

    # Header
    st.markdown(
        f"""
        <div class="cnxh-hero">
            <div class="cnxh-hero-course">{svg_icon("book", 13)} {html.escape(meta.get('course', 'SP1035'))} · {html.escape(meta.get('title', 'Chủ nghĩa xã hội khoa học'))}</div>
            <h1 class="cnxh-hero-title">Tổng quan tiến độ ôn thi</h1>
            <p class="cnxh-hero-sub">{html.escape(meta.get('examNote', ''))}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if meta.get("note"):
        st.info(f"**Lưu ý của giảng viên:** {meta['note']}")

    # Key metrics
    cols = st.columns(5)
    cards = [
        ("Đã làm (7 chương)", f"{done_core}/{total_core}", f"Tổng {done_all}/{total_all} câu"),
        ("Độ chính xác", f"{acc:.1f}%" if attempts else "—", f"{correct_sum}/{attempts} lượt đúng"),
        ("Đã thuộc", str(len(mast_set)), f"{len(mast_set)/total_all*100:.0f}% ngân hàng" if total_all else ""),
        ("Cần ôn lại", str(len(wrong_set | bm_set)), f"{len(wrong_set)} sai · {len(bm_set)} đánh dấu"),
        ("Hôm nay", f"{daily_n} câu", today_key()),
    ]
    for col, (lbl, val, sub) in zip(cols, cards):
        with col:
            st.markdown(_render_metric_card(lbl, val, sub), unsafe_allow_html=True)

    st.write("")

    # Quick actions
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if st.button("Bắt đầu luyện tập", type="primary", use_container_width=True, key="home_go_prac"):
            navigate_to("Luyện tập")
    with c2:
        if st.button(f"Ôn câu sai ({len(wrong_set)})", use_container_width=True, key="home_go_wrong"):
            navigate_to("Ôn lại")
    with c3:
        if st.button("Thi thử 50 phút", use_container_width=True, key="home_go_exam"):
            navigate_to("Thi thử")
    with c4:
        if st.button("Lý thuyết & CĐR", use_container_width=True, key="home_go_theory"):
            navigate_to("Lý thuyết")

    st.divider()

    # Progress by chapter (2-column Swiss grid)
    st.subheader("Tiến độ theo từng chương")
    ordered_chapters = [c for c in chapters if c["id"] > 0] + [c for c in chapters if c["id"] == 0]
    for row_start in range(0, len(ordered_chapters), 2):
        row_cols = st.columns(2)
        for col, ch in zip(row_cols, ordered_chapters[row_start : row_start + 2]):
            ch_id = ch["id"]
            ch_qs = [q for q in qs if q.get("ch") == ch_id]
            n_total = len(ch_qs)
            n_done = sum(1 for q in ch_qs if q["id"] in st_map)
            n_mast = sum(1 for q in ch_qs if q["id"] in mast_set)
            n_wrong = sum(1 for q in ch_qs if q["id"] in wrong_set)
            ch_att = sum(int(st_map[q["id"]][0]) for q in ch_qs if q["id"] in st_map)
            ch_ok = sum(int(st_map[q["id"]][1]) for q in ch_qs if q["id"] in st_map)
            ch_acc = f"{ch_ok / ch_att * 100:.0f}%" if ch_att else "—"
            ratio = (n_done / n_total) if n_total else 0.0
            meta_txt = level_badge(ch.get("lv", 0))
            if ch_id > 0:
                meta_txt += f" · {ch.get('lt', 0)}h LT / {ch.get('th', 0)}h TH / {ch.get('btl', 0)}h BTL"

            with col:
                with st.container(border=True):
                    st.markdown(f"**{ch['name']}**")
                    st.caption(meta_txt)
                    st.markdown(
                        f'<div style="display:flex;justify-content:space-between;align-items:baseline;font-size:0.86rem;margin:0.25rem 0 0.35rem 0;">'
                        f'<span class="cnxh-mono"><b>{n_done}/{n_total}</b> câu · Chính xác <b>{ch_acc}</b></span>'
                        f'<span style="color:var(--text-muted);font-size:0.8rem;">{n_mast} thuộc · {n_wrong} sai</span>'
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                    st.progress(ratio)

    # Exam history
    hist = prog.get("hist") or []
    st.divider()
    st.subheader("Lịch sử thi thử gần đây")
    if not hist:
        st.caption("Chưa có lần thi thử nào. Vào mục **Thi thử** để làm đề bấm giờ.")
    else:
        rows = []
        for h in hist[:15]:
            rows.append(
                {
                    "Ngày": h.get("date", "—"),
                    "Đề thi": h.get("name", "Đề thi thử"),
                    "Điểm (thang 10)": f"{float(h.get('score10', 0)):.2f}",
                    "Số câu đúng": f"{h.get('correct', 0)}/{h.get('total', 0)}",
                    "Thời gian": h.get("time_str", "—"),
                }
            )
        st.dataframe(rows, use_container_width=True, hide_index=True)

    # Danger zone: reset progress
    with st.expander("Đặt lại toàn bộ tiến độ"):
        st.warning("Hành động này sẽ xóa toàn bộ thống kê trả lời, câu sai, đánh dấu, lịch sử thi và checklist CĐR trong hồ sơ hiện tại.")
        confirm = st.checkbox("Tôi hiểu và muốn đặt lại toàn bộ tiến độ", key="home_reset_confirm")
        if st.button("Xóa & đặt lại tiến độ", disabled=not confirm, key="home_reset_btn"):
            st.session_state["prog"] = empty_progress()
            for k in ("prac_run", "rev_wrong_run", "rev_bm_run", "exam_state"):
                st.session_state.pop(k, None)
            mark_dirty(step=1, force=True)
            st.success("Đã đặt lại tiến độ về 0.")
            st.rerun()
