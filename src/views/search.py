"""Tra cứu (Diacritic-insensitive Search) view."""
from __future__ import annotations

import html
import math
from typing import Any

import streamlit as st

from src.data_loader import LETTERS, SOURCE_OPTIONS, fold_vi, format_tags_html
from src.progress import toggle_bookmark
from src.sync import get_prog, mark_dirty

PAGE_SIZE = 20


def render_search(data: dict[str, Any]) -> None:
    qs = data.get("qs", [])
    chapters = data.get("chapters", [])
    ch_map = data["_ch_map"]
    prog = get_prog()
    bm_set = set(prog.get("bm", []))

    st.title("Tra cứu ngân hàng câu hỏi")
    st.caption(f"Tìm kiếm **không dấu** trên toàn bộ **{len(qs)}** câu hỏi, phương án và lời giải.")

    query = st.text_input(
        "Nhập từ khóa cần tìm (vd: 'tuyen ngon', 'smls', 'dan chu')",
        placeholder="Gõ từ khóa tiếng Việt có dấu hoặc không dấu...",
        key="srch_query",
    )

    f1, f2, f3 = st.columns([1.4, 1.4, 1.2])
    with f1:
        ch_filter = st.selectbox(
            "Chương",
            options=[-1] + [c["id"] for c in chapters],
            format_func=lambda cid: "Tất cả chương" if cid == -1 else ch_map.get(cid, {}).get("short", f"Ch.{cid}"),
            key="srch_ch",
        )
    with f2:
        src_filter = st.selectbox(
            "Nguồn",
            options=list(SOURCE_OPTIONS.keys()),
            format_func=lambda k: SOURCE_OPTIONS[k],
            key="srch_src",
        )
    with f3:
        st.write("")
        show_ans = st.checkbox("Hiện sẵn đáp án & giải thích", value=False, key="srch_show_ans")

    q_norm = fold_vi(query).strip()
    matches: list[dict[str, Any]] = []
    for q in qs:
        if ch_filter != -1 and q.get("ch") != ch_filter:
            continue
        if src_filter != "all" and src_filter not in (q.get("g") or []):
            continue
        if q_norm:
            haystack = " ".join(
                [
                    q.get("q", ""),
                    " ".join(q.get("o") or []),
                    q.get("e", ""),
                    q.get("r", ""),
                ]
            )
            if q_norm not in fold_vi(haystack):
                continue
        matches.append(q)

    total = len(matches)
    total_pages = max(1, math.ceil(total / PAGE_SIZE))

    # Pagination controls
    p_l, p_r = st.columns([3, 1.2])
    with p_l:
        st.markdown(f"Tìm thấy **{total}** câu hỏi.")
    with p_r:
        page = st.number_input(
            f"Trang (1–{total_pages})",
            min_value=1,
            max_value=total_pages,
            value=1,
            step=1,
            key=f"srch_page_{q_norm}_{ch_filter}_{src_filter}",
        )

    start = (int(page) - 1) * PAGE_SIZE
    end = min(total, start + PAGE_SIZE)

    for q in matches[start:end]:
        qid = q["id"]
        ch_short = ch_map.get(q.get("ch"), {}).get("short", f"Ch.{q.get('ch', '')}")
        with st.container(border=True):
            c_l, c_r = st.columns([4.2, 1])
            with c_l:
                st.markdown(
                    f'<div class="cnxh-qmeta">'
                    f'<span class="cnxh-badge cnxh-badge-ch">{html.escape(ch_short)}</span> '
                    f"{format_tags_html(q)}</div>"
                    f'<div style="margin-top:0.35rem;font-weight:600;">{html.escape(q.get("q", ""))}</div>',
                    unsafe_allow_html=True,
                )
            with c_r:
                is_bm = qid in bm_set
                if st.button(
                    "Đã lưu" if is_bm else "Đánh dấu",
                    key=f"srch_bm_{qid}",
                    type="primary" if is_bm else "secondary",
                    use_container_width=True,
                ):
                    toggle_bookmark(prog, qid)
                    mark_dirty(step=1, force=True)
                    st.rerun()

            with st.expander("Xem đáp án & lời giải", expanded=show_ans):
                opts = q.get("o") or []
                ans_idx = int(q.get("a", 0))
                for oi, text in enumerate(opts):
                    letter = LETTERS[oi] if oi < len(LETTERS) else str(oi + 1)
                    if oi == ans_idx:
                        st.markdown(
                            f'<div class="cnxh-opt cnxh-opt-ok"><b>✓ {letter}.</b> {html.escape(text)}</div>',
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f'<div class="cnxh-opt cnxh-opt-dim"><b>{letter}.</b> {html.escape(text)}</div>',
                            unsafe_allow_html=True,
                        )
                if q.get("e"):
                    st.info(q["e"])
                if q.get("r"):
                    st.caption(f"Nguồn: {q['r']}")
