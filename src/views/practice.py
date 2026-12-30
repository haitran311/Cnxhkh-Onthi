"""Luyện tập (Practice) view and shared question runner."""
from __future__ import annotations

import html
import random
from typing import Any

import streamlit as st

from src.data_loader import (
    LETTERS,
    SOURCE_OPTIONS,
    STATUS_OPTIONS,
    filter_questions,
    format_tags_html,
    option_order,
)
from src.progress import record_answer, toggle_bookmark, toggle_mastered
from src.sync import get_prog, mark_dirty
from src.theme import svg_icon


def render_question_runner(
    data: dict[str, Any],
    run_key: str,
    title: str,
    on_exit_label: str = "Đổi bộ lọc",
    show_streak: bool = False,
) -> bool:
    """Render an interactive question session stored at st.session_state[run_key].

    Returns True while the runner is active, False if exited/cleared.
    """
    run = st.session_state.get(run_key)
    if not run:
        return False

    by_id = data["_by_id"]
    ch_map = data["_ch_map"]
    secs = data.get("secs", [])
    prog = get_prog()

    q_ids: list[str] = [qid for qid in run.get("ids", []) if qid in by_id]
    if not q_ids:
        st.info("Không còn câu hỏi nào trong phiên này.")
        if st.button(on_exit_label, key=f"{run_key}_empty_exit"):
            st.session_state.pop(run_key, None)
            st.rerun()
        return False

    total = len(q_ids)
    cur = max(0, min(total - 1, int(run.get("cur", 0))))
    run["cur"] = cur
    ans_map: dict[int, int] = run.setdefault("ans", {})

    answered_n = len(ans_map)
    correct_n = sum(1 for idx, choice in ans_map.items() if idx < total and choice == by_id[q_ids[idx]]["a"])
    wrong_n = answered_n - correct_n

    # Top bar
    hdr_l, hdr_r = st.columns([3, 1.5])
    with hdr_l:
        st.markdown(f"### {title}")
        st.caption(f"Câu **{cur + 1}/{total}** · Đã làm: **{answered_n}** · Đúng: **{correct_n}** · Sai: **{wrong_n}**")
    with hdr_r:
        b1, b2 = st.columns(2)
        with b1:
            if st.button("Làm lại", key=f"{run_key}_restart", use_container_width=True):
                new_ids = list(q_ids)
                if run.get("shuffle_q"):
                    random.shuffle(new_ids)
                run["ids"] = new_ids
                run["ords"] = [option_order(by_id[qid], shuffle=run.get("shuffle_o", True)) for qid in new_ids]
                run["ans"] = {}
                run["cur"] = 0
                st.rerun()
        with b2:
            if st.button(on_exit_label, key=f"{run_key}_exit", use_container_width=True):
                st.session_state.pop(run_key, None)
                st.rerun()

    st.progress(answered_n / total if total else 0.0)

    # Current question
    qid = q_ids[cur]
    q = by_id[qid]
    order: list[int] = run["ords"][cur]
    opts: list[str] = q.get("o", [])
    correct_idx = int(q.get("a", 0))
    chosen_idx = ans_map.get(cur)
    is_answered = chosen_idx is not None

    bm_set = set(prog.get("bm", []))
    mast_set = set(prog.get("mast", []))
    wrong_set = set(prog.get("wrong", []))
    q_stat = prog.get("st", {}).get(qid)

    ch_obj = ch_map.get(q.get("ch"))
    sec_idx = q.get("s", 0)
    sec_label = secs[sec_idx]["k"] if 0 <= sec_idx < len(secs) else ""
    ch_label = ch_obj["short"] if ch_obj else f"Ch.{q.get('ch', '')}"

    with st.container(border=True):
        # Question metadata row & quick actions
        meta_l, meta_bm, meta_ma = st.columns([3.5, 1, 1])
        with meta_l:
            streak_html = ""
            if show_streak and qid in wrong_set:
                streak = int(q_stat[2]) if q_stat else 0
                streak_html = f' <span class="cnxh-badge cnxh-badge-warn">Chuỗi đúng: {streak}/2</span>'
            tags_html = format_tags_html(q)
            st.markdown(
                f'<div class="cnxh-qmeta"><span class="cnxh-badge cnxh-badge-ch">{html.escape(ch_label)}'
                f'{" · " + html.escape(sec_label) if sec_label else ""}</span> {tags_html}{streak_html}</div>',
                unsafe_allow_html=True,
            )
        with meta_bm:
            is_bm = qid in bm_set
            if st.button(
                "Đã lưu" if is_bm else "Đánh dấu",
                key=f"{run_key}_bm_{cur}_{qid}",
                type="primary" if is_bm else "secondary",
                use_container_width=True,
            ):
                toggle_bookmark(prog, qid)
                mark_dirty(step=1, force=True)
                st.rerun()
        with meta_ma:
            is_ma = qid in mast_set
            if st.button(
                "Đã thuộc" if is_ma else "Đánh dấu thuộc",
                key=f"{run_key}_ma_{cur}_{qid}",
                use_container_width=True,
            ):
                toggle_mastered(prog, qid)
                mark_dirty(step=1, force=True)
                st.rerun()

        st.markdown(f'<div class="cnxh-qtext">{html.escape(q.get("q", ""))}</div>', unsafe_allow_html=True)
        st.write("")

        # Options
        if not is_answered:
            for disp_i, orig_i in enumerate(order):
                letter = LETTERS[disp_i] if disp_i < len(LETTERS) else str(disp_i + 1)
                opt_text = opts[orig_i]
                if st.button(
                    f"**{letter}.**  {opt_text}",
                    key=f"{run_key}_opt_{cur}_{orig_i}",
                    use_container_width=True,
                ):
                    ans_map[cur] = orig_i
                    is_ok = orig_i == correct_idx
                    record_answer(prog, qid, is_ok)
                    mark_dirty(step=1, force=False)
                    st.rerun()
        else:
            for disp_i, orig_i in enumerate(order):
                letter = LETTERS[disp_i] if disp_i < len(LETTERS) else str(disp_i + 1)
                opt_text = html.escape(opts[orig_i])
                if orig_i == correct_idx:
                    cls = "cnxh-opt cnxh-opt-ok"
                    mark_html = svg_icon("check", 15) + " "
                elif orig_i == chosen_idx:
                    cls = "cnxh-opt cnxh-opt-bad"
                    mark_html = svg_icon("x", 15) + " "
                else:
                    cls = "cnxh-opt cnxh-opt-dim"
                    mark_html = ""
                st.markdown(
                    f'<div class="{cls}"><span><b>{mark_html}{letter}.</b> {opt_text}</span></div>',
                    unsafe_allow_html=True,
                )

            # Explanation box
            was_ok = chosen_idx == correct_idx
            exp_cls = "cnxh-exp-ok" if was_ok else "cnxh-exp-bad"
            correct_disp = order.index(correct_idx) if correct_idx in order else correct_idx
            correct_letter = LETTERS[correct_disp] if correct_disp < len(LETTERS) else str(correct_disp + 1)
            head = (
                "Chính xác!" if was_ok else f"Chưa đúng — Đáp án đúng là {correct_letter}."
            )
            if was_ok and show_streak:
                new_streak = int(prog.get("st", {}).get(qid, [0, 0, 0])[2])
                if qid not in prog.get("wrong", []):
                    head += " (Đã gỡ khỏi danh sách câu sai)"
                else:
                    head += f" (Chuỗi đúng {new_streak}/2)"

            head_icon = svg_icon("check", 16) if was_ok else svg_icon("x", 16)
            exp_text = html.escape(q.get("e") or "Chưa có lời giải chi tiết cho câu này.")
            ref_html = (
                f'<div class="cnxh-exp-ref">{svg_icon("book", 13)} <span>Nguồn: {html.escape(q["r"])}</span></div>'
                if q.get("r")
                else ""
            )
            st.markdown(
                f'<div class="cnxh-exp {exp_cls}">'
                f'<div class="cnxh-exp-head">{head_icon}<span>{html.escape(head)}</span></div>'
                f"<div>{exp_text}</div>"
                f"{ref_html}"
                f"</div>",
                unsafe_allow_html=True,
            )

    # Navigation bar
    nav_l, nav_m, nav_r = st.columns([1.2, 2, 1.2])
    with nav_l:
        if st.button("← Câu trước", disabled=(cur == 0), key=f"{run_key}_prev", use_container_width=True):
            run["cur"] = cur - 1
            st.rerun()
    with nav_m:
        jump = st.selectbox(
            "Chuyển nhanh tới câu",
            options=list(range(total)),
            index=cur,
            format_func=lambda i: (
                f"Câu {i + 1}"
                + (
                    " (✓)"
                    if i in ans_map and ans_map[i] == by_id[q_ids[i]]["a"]
                    else " (✗)"
                    if i in ans_map
                    else ""
                )
            ),
            label_visibility="collapsed",
            key=f"{run_key}_jump_{cur}",
        )
        if jump != cur:
            run["cur"] = jump
            st.rerun()
    with nav_r:
        if cur < total - 1:
            if st.button(
                "Câu tiếp →",
                type="primary" if is_answered else "secondary",
                key=f"{run_key}_next",
                use_container_width=True,
            ):
                run["cur"] = cur + 1
                st.rerun()
        else:
            st.button("Câu cuối", disabled=True, key=f"{run_key}_end", use_container_width=True)

    # Session complete banner
    if answered_n == total:
        pct = correct_n / total * 100
        st.success(f"Hoàn thành phiên luyện tập: **{correct_n}/{total}** câu đúng (**{pct:.1f}%**).")

    return True


def render_practice(data: dict[str, Any]) -> None:
    qs = data.get("qs", [])
    secs = data.get("secs", [])
    prog = get_prog()

    if st.session_state.get("prac_run"):
        render_question_runner(
            data,
            run_key="prac_run",
            title=st.session_state["prac_run"].get("label", "Phiên luyện tập"),
            on_exit_label="Đổi bộ lọc",
        )
        return

    st.title("Luyện tập trắc nghiệm")
    st.caption("Chọn chương, mục kiến thức, nguồn đề và trạng thái để tạo phiên luyện tập tùy chỉnh.")

    # Quick scope presets
    st.markdown("**Chọn nhanh phạm vi**")
    p1, p2, p3, p4 = st.columns(4)
    core_sec_indices = [i for i, s in enumerate(secs) if s.get("ch", 0) > 0]

    def _start_preset(label: str, items: list[dict[str, Any]], shuffle_q: bool = True) -> None:
        if not items:
            st.warning("Không có câu hỏi nào phù hợp với bộ lọc này.")
            return
        ids = [q["id"] for q in items]
        if shuffle_q:
            random.shuffle(ids)
        by_id = data["_by_id"]
        st.session_state["prac_run"] = {
            "label": label,
            "ids": ids,
            "ords": [option_order(by_id[qid], shuffle=True) for qid in ids],
            "ans": {},
            "cur": 0,
            "shuffle_q": shuffle_q,
            "shuffle_o": True,
        }
        st.rerun()

    with p1:
        if st.button("Ngẫu nhiên 20 câu (7 chương)", use_container_width=True, key="prac_pre_20"):
            pool = filter_questions(qs, prog, set(core_sec_indices))
            random.shuffle(pool)
            _start_preset("Ngẫu nhiên 20 câu", pool[:20])
    with p2:
        if st.button("Câu chưa làm (7 chương)", use_container_width=True, key="prac_pre_new"):
            pool = filter_questions(qs, prog, set(core_sec_indices), status="new")
            _start_preset("Câu chưa làm", pool)
    with p3:
        if st.button("BK-LMS 10/10 (60 câu)", use_container_width=True, key="prac_pre_lms"):
            pool = filter_questions(qs, prog, set(core_sec_indices), src="lms")
            _start_preset("BK-LMS 10/10", pool, shuffle_q=False)
    with p4:
        if st.button("24 câu CĐR mới", use_container_width=True, key="prac_pre_cdr"):
            pool = filter_questions(qs, prog, set(core_sec_indices), src="cdr_moi")
            _start_preset("CĐR mới · Tự soạn GT", pool, shuffle_q=False)

    st.write("")

    with st.container(border=True):
        st.subheader("Bộ lọc chi tiết")
        sec_labels = {
            i: f"{s['k']} — {s['t'].split('.', 2)[-1].strip() if '.' in s['t'] else s['t']} ({sum(1 for q in qs if q.get('s') == i)} câu)"
            for i, s in enumerate(secs)
        }
        selected_secs = st.multiselect(
            "Chọn mục kiến thức (mặc định đủ 7 chương chính)",
            options=list(range(len(secs))),
            default=core_sec_indices,
            format_func=lambda i: sec_labels[i],
            key="prac_secs",
        )

        f1, f2, f3 = st.columns(3)
        with f1:
            src = st.selectbox(
                "Nguồn câu hỏi",
                options=list(SOURCE_OPTIONS.keys()),
                format_func=lambda k: SOURCE_OPTIONS[k],
                key="prac_src",
            )
        with f2:
            status = st.selectbox(
                "Trạng thái học",
                options=list(STATUS_OPTIONS.keys()),
                format_func=lambda k: STATUS_OPTIONS[k],
                key="prac_status",
            )
        with f3:
            limit_choice = st.selectbox(
                "Số lượng câu",
                options=["Tất cả", 20, 40, 60, 100],
                key="prac_limit",
            )

        o1, o2, o3 = st.columns(3)
        with o1:
            exclude_mr = st.checkbox("Ẩn câu mở rộng (giáo trình cũ)", value=False, key="prac_ex_mr")
        with o2:
            shuffle_q = st.checkbox("Xáo trộn thứ tự câu hỏi", value=True, key="prac_shuf_q")
        with o3:
            shuffle_o = st.checkbox("Xáo trộn đáp án A/B/C/D", value=True, key="prac_shuf_o")

        matched = filter_questions(
            qs,
            prog,
            sec_indices=set(selected_secs),
            src=src,
            status=status,
            exclude_mr=exclude_mr,
        )

        st.markdown(f"Tìm thấy **{len(matched)}** câu hỏi phù hợp.")
        if st.button(
            "Bắt đầu phiên luyện tập",
            type="primary",
            disabled=(len(matched) == 0),
            key="prac_start_btn",
        ):
            chosen = list(matched)
            if shuffle_q:
                random.shuffle(chosen)
            if isinstance(limit_choice, int):
                chosen = chosen[:limit_choice]
            by_id = data["_by_id"]
            ids = [q["id"] for q in chosen]
            st.session_state["prac_run"] = {
                "label": f"Luyện tập ({len(ids)} câu)",
                "ids": ids,
                "ords": [option_order(by_id[qid], shuffle=shuffle_o) for qid in ids],
                "ans": {},
                "cur": 0,
                "shuffle_q": shuffle_q,
                "shuffle_o": shuffle_o,
            }
            st.rerun()
