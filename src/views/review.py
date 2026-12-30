"""Ôn lại (Review wrong & bookmarked questions) view."""
from __future__ import annotations

import html
import random
from typing import Any

import streamlit as st

from src.data_loader import format_tags_html, option_order
from src.progress import remove_from_wrong, toggle_bookmark
from src.sync import get_prog, mark_dirty
from src.views.practice import render_question_runner


def _start_review(data: dict[str, Any], run_key: str, label: str, ids: list[str], shuffle_q: bool = True) -> None:
    by_id = data["_by_id"]
    clean_ids = [qid for qid in ids if qid in by_id]
    if not clean_ids:
        return
    if shuffle_q:
        random.shuffle(clean_ids)
    st.session_state[run_key] = {
        "label": label,
        "ids": clean_ids,
        "ords": [option_order(by_id[qid], shuffle=True) for qid in clean_ids],
        "ans": {},
        "cur": 0,
        "shuffle_q": shuffle_q,
        "shuffle_o": True,
    }
    st.rerun()


def render_review(data: dict[str, Any]) -> None:
    prog = get_prog()
    by_id = data["_by_id"]
    ch_map = data["_ch_map"]
    st_map = prog.get("st", {})

    wrong_ids = [qid for qid in prog.get("wrong", []) if qid in by_id]
    bm_ids = [qid for qid in prog.get("bm", []) if qid in by_id]

    st.title("Ôn lại câu sai & đã đánh dấu")
    st.caption(
        f"Đang có **{len(wrong_ids)}** câu làm sai · **{len(bm_ids)}** câu đã đánh dấu. "
        "Trả lời đúng **2 lần liên tiếp** sẽ tự động gỡ câu khỏi danh sách câu sai."
    )

    tab_w, tab_b = st.tabs(["Câu làm sai", "Câu đã đánh dấu"])

    with tab_w:
        if st.session_state.get("rev_wrong_run"):
            render_question_runner(
                data,
                run_key="rev_wrong_run",
                title="Ôn lại câu làm sai",
                on_exit_label="Quay lại danh sách",
                show_streak=True,
            )
        elif not wrong_ids:
            st.success("Tuyệt vời! Bạn hiện không có câu nào trong danh sách cần ôn lại.")
        else:
            c1, c2 = st.columns([2, 1])
            with c1:
                if st.button(
                    f"Bắt đầu ôn {len(wrong_ids)} câu sai",
                    type="primary",
                    key="rev_start_wrong",
                    use_container_width=True,
                ):
                    _start_review(data, "rev_wrong_run", "Ôn câu sai", wrong_ids)
            with c2:
                if st.button("Trộn 20 câu sai", key="rev_start_wrong_20", use_container_width=True):
                    sample = list(wrong_ids)
                    random.shuffle(sample)
                    _start_review(data, "rev_wrong_run", "Ôn 20 câu sai", sample[:20], shuffle_q=False)

            st.write("")
            for qid in wrong_ids[:50]:
                q = by_id[qid]
                rec = st_map.get(qid, [0, 0, 0])
                streak = int(rec[2]) if len(rec) >= 3 else 0
                ch_short = ch_map.get(q.get("ch"), {}).get("short", f"Ch.{q.get('ch', '')}")
                with st.container(border=True):
                    col_q, col_act = st.columns([4.2, 1])
                    with col_q:
                        st.markdown(
                            f'<div class="cnxh-qmeta">'
                            f'<span class="cnxh-badge cnxh-badge-ch">{html.escape(ch_short)}</span> '
                            f'<span class="cnxh-badge cnxh-badge-warn">Chuỗi đúng: {streak}/2</span> '
                            f"{format_tags_html(q)}</div>"
                            f"<div style='margin-top:0.3rem;'>{html.escape(q.get('q', ''))}</div>",
                            unsafe_allow_html=True,
                        )
                    with col_act:
                        if st.button("Đã hiểu (gỡ)", key=f"rev_rm_{qid}", use_container_width=True):
                            remove_from_wrong(prog, qid)
                            mark_dirty(step=1, force=True)
                            st.rerun()
            if len(wrong_ids) > 50:
                st.caption(f"Đang hiển thị 50/{len(wrong_ids)} câu đầu tiên. Bấm **Bắt đầu ôn** để làm tất cả.")

    with tab_b:
        if st.session_state.get("rev_bm_run"):
            render_question_runner(
                data,
                run_key="rev_bm_run",
                title="Ôn lại câu đã đánh dấu",
                on_exit_label="Quay lại danh sách",
            )
        elif not bm_ids:
            st.info("Chưa có câu hỏi nào được đánh dấu. Bấm nút **Đánh dấu** khi luyện tập hoặc tra cứu.")
        else:
            if st.button(
                f"Bắt đầu ôn {len(bm_ids)} câu đã đánh dấu",
                type="primary",
                key="rev_start_bm",
            ):
                _start_review(data, "rev_bm_run", "Ôn câu đã đánh dấu", bm_ids)

            st.write("")
            for qid in bm_ids[:50]:
                q = by_id[qid]
                ch_short = ch_map.get(q.get("ch"), {}).get("short", f"Ch.{q.get('ch', '')}")
                with st.container(border=True):
                    col_q, col_act = st.columns([4.2, 1])
                    with col_q:
                        st.markdown(
                            f'<div class="cnxh-qmeta">'
                            f'<span class="cnxh-badge cnxh-badge-ch">{html.escape(ch_short)}</span> '
                            f"{format_tags_html(q)}</div>"
                            f"<div style='margin-top:0.3rem;'>{html.escape(q.get('q', ''))}</div>",
                            unsafe_allow_html=True,
                        )
                    with col_act:
                        if st.button("Bỏ đánh dấu", key=f"rev_unbm_{qid}", use_container_width=True):
                            toggle_bookmark(prog, qid)
                            mark_dirty(step=1, force=True)
                            st.rerun()
            if len(bm_ids) > 50:
                st.caption(f"Đang hiển thị 50/{len(bm_ids)} câu đầu tiên.")
