"""Lý thuyết (Theory) view — 5 tabs matching the original web app."""
from __future__ import annotations

import html
from typing import Any

import streamlit as st

from src.data_loader import level_badge
from src.progress import toggle_cdr
from src.sync import get_prog, mark_dirty


def render_theory(data: dict[str, Any]) -> None:
    meta = data.get("meta", {})
    chapters = [c for c in data.get("chapters", []) if c["id"] > 0]
    secs = data.get("secs", [])
    cdr = data.get("cdr", [])
    compares = data.get("compares", [])
    essays = data.get("essays", [])
    facts = data.get("facts", [])
    prog = get_prog()

    st.title("Lý thuyết & đề cương SP1035")
    yt_url = meta.get("youtubeUrl")
    if yt_url:
        st.markdown(f"[Mở playlist video bài giảng CNXHKH trên YouTube]({yt_url})")

    total_cdr = sum(len(c.get("items", [])) for c in cdr)
    t_sum, t_cdr, t_cmp, t_ess, t_fact = st.tabs(
        [
            f"Tóm tắt ({len(secs)} mục)",
            f"Checklist CĐR ({total_cdr} mục)",
            f"Bảng so sánh ({len(compares)})",
            f"Dàn ý tự luận ({len(essays)})",
            f"Mốc năm & bẫy ({len(facts)})",
        ]
    )

    # Tab 1: Summaries
    with t_sum:
        ch_choice = st.selectbox(
            "Lọc theo chương",
            options=[0] + [c["id"] for c in chapters],
            format_func=lambda cid: "Tất cả 7 chương" if cid == 0 else next((c["name"] for c in chapters if c["id"] == cid), f"Ch.{cid}"),
            key="th_ch_sel",
        )
        shown_secs = [s for s in secs if s.get("ch", 0) > 0 and (ch_choice == 0 or s.get("ch") == ch_choice)]
        for s in shown_secs:
            with st.expander(f"{s['t']}  ·  {level_badge(s.get('lv', 0))}", expanded=(ch_choice != 0)):
                if s.get("note"):
                    st.info(s["note"])

                defs = s.get("defs") or []
                if defs:
                    st.markdown("**Khái niệm trọng tâm**")
                    for term, meaning in defs:
                        st.markdown(f"- **{term}**: {meaning}")

                emph = s.get("emph") or []
                if emph:
                    st.markdown("**Điểm nhấn hay ra thi**")
                    for item in emph:
                        st.markdown(
                            f'<div class="cnxh-emph">{html.escape(str(item))}</div>',
                            unsafe_allow_html=True,
                        )

                summary = s.get("sum") or []
                if summary:
                    st.markdown("**Nội dung chính**")
                    for bullet in summary:
                        st.markdown(f"- {bullet}")

                traps = s.get("traps") or []
                if traps:
                    st.markdown("**Bẫy đề thường gặp**")
                    for trap in traps:
                        st.warning(str(trap))

    # Tab 2: CDR Checklist
    with t_cdr:
        cdr_done = set(prog.get("cdr_done", []))
        total_items = sum(len(c.get("items", [])) for c in cdr)
        done_count = sum(
            1
            for c in cdr
            for idx in range(len(c.get("items", [])))
            if f"{c['ch']}:{idx}" in cdr_done
        )
        st.markdown(f"### {meta.get('cdrTitle', 'Chuẩn đầu ra từng chương')}")
        st.progress(done_count / total_items if total_items else 0.0)
        st.caption(f"Đã ôn xong **{done_count}/{total_items}** mục chuẩn đầu ra.")

        changed = False
        for c in cdr:
            ch_num = c["ch"]
            items = c.get("items", [])
            ch_done = sum(1 for i in range(len(items)) if f"{ch_num}:{i}" in cdr_done)
            with st.expander(
                f"{c['name']}  ({ch_done}/{len(items)} · {c.get('lt', 0)}h LT / {c.get('th', 0)}h TH / {c.get('btl', 0)}h BTL)",
                expanded=True,
            ):
                for idx, text in enumerate(items):
                    key = f"{ch_num}:{idx}"
                    prev_val = key in cdr_done
                    new_val = st.checkbox(str(text), value=prev_val, key=f"cdr_cb_{ch_num}_{idx}")
                    if new_val != prev_val:
                        toggle_cdr(prog, key, new_val)
                        changed = True
        if changed:
            mark_dirty(step=1, force=False)
            st.rerun()

    # Tab 3: Comparison tables
    with t_cmp:
        for comp in compares:
            st.markdown(f"#### {comp.get('t', '')}")
            if comp.get("note"):
                st.caption(comp["note"])
            cols = comp.get("cols") or []
            rows = comp.get("rows") or []
            if cols and rows:
                table_data = [{cols[i]: (r[i] if i < len(r) else "") for i in range(len(cols))} for r in rows]
                st.table(table_data)
            st.write("")

    # Tab 4: Essays
    with t_ess:
        for ess in essays:
            title = f"Câu {ess.get('num', '')} (Ch.{ess.get('ch', '')}): {ess.get('t', '')}"
            with st.expander(title, expanded=False):
                for pt in ess.get("pts", []):
                    st.markdown(f"- {pt}")

    # Tab 5: Facts / Milestones / Traps
    with t_fact:
        for grp in facts:
            st.markdown(f"#### {grp.get('cat', '')}")
            items = grp.get("items") or []
            if items:
                table_data = [
                    {"Mốc / Từ khóa": str(it[0]) if len(it) > 0 else "", "Nội dung cần nhớ": str(it[1]) if len(it) > 1 else ""}
                    for it in items
                ]
                st.table(table_data)
            st.write("")
