"""Thi thử (Timed Mock Exam) view — recalculates remaining time on every interaction."""
from __future__ import annotations

import html
import random
import time
from datetime import datetime
from typing import Any

import streamlit as st

from src.data_loader import LETTERS, format_tags_html, get_core_questions, option_order
from src.progress import add_exam_history, record_answer
from src.sync import get_prog, mark_dirty
from src.theme import svg_icon


def _fmt_mmss(seconds: float) -> str:
    total = max(0, int(seconds))
    return f"{total // 60:02d}:{total % 60:02d}"


def _best_for_exam(hist: list[dict[str, Any]], ex_id: str) -> dict[str, Any] | None:
    best = None
    for h in hist:
        if h.get("exam_id") == ex_id:
            if best is None or float(h.get("score10", 0)) > float(best.get("score10", 0)):
                best = h
    return best


def _start_exam(data: dict[str, Any], ex_id: str, name: str, q_ids: list[str], time_min: int, shuffle_opts: bool = True) -> None:
    by_id = data["_by_id"]
    clean_ids = [qid for qid in q_ids if qid in by_id]
    if not clean_ids:
        st.warning("Đề thi không có câu hỏi hợp lệ.")
        return
    st.session_state["exam_state"] = {
        "id": ex_id,
        "name": name,
        "duration_sec": int(time_min) * 60,
        "start_ts": time.time(),
        "q_ids": clean_ids,
        "opt_orders": [option_order(by_id[qid], shuffle=shuffle_opts) for qid in clean_ids],
        "answers": {},
        "flagged": [],
        "cur_idx": 0,
        "submitted": False,
        "auto_submitted": False,
        "finished_ts": None,
        "recorded": False,
    }
    st.rerun()


def _finalize_exam(data: dict[str, Any], state: dict[str, Any], auto: bool = False) -> None:
    if state.get("submitted"):
        return
    now = time.time()
    state["submitted"] = True
    state["auto_submitted"] = auto
    state["finished_ts"] = now

    if not state.get("recorded"):
        by_id = data["_by_id"]
        prog = get_prog()
        q_ids = state["q_ids"]
        answers = state["answers"]
        correct_n = 0
        for idx, qid in enumerate(q_ids):
            q = by_id[qid]
            chosen = answers.get(idx)
            is_ok = (chosen is not None) and (chosen == q["a"])
            if is_ok:
                correct_n += 1
            record_answer(prog, qid, is_ok)

        total = len(q_ids)
        score10 = (correct_n / total * 10) if total else 0.0
        elapsed = min(state["duration_sec"], max(0, now - state["start_ts"]))
        add_exam_history(
            prog,
            {
                "exam_id": state["id"],
                "name": state["name"],
                "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "correct": correct_n,
                "total": total,
                "score10": round(score10, 2),
                "time_sec": int(elapsed),
                "time_str": _fmt_mmss(elapsed),
            },
        )
        state["recorded"] = True
        mark_dirty(step=1, force=True)


def _render_lobby(data: dict[str, Any]) -> None:
    prog = get_prog()
    hist = prog.get("hist", [])
    exams = data.get("exams", [])
    core_qs = get_core_questions(data.get("qs", []))
    chapters = [c for c in data.get("chapters", []) if c["id"] > 0]

    st.title("Thi thử SP1035")
    st.caption(
        "Đồng hồ đếm ngược tính theo thời gian thực và **cập nhật mỗi khi bạn chọn đáp án hoặc chuyển câu** "
        "(tự động nộp bài nếu hết giờ). Sau khi nộp sẽ lưu điểm & đồng bộ Gist."
    )

    # Preset exam cards (2 columns)
    st.subheader(f"{len(exams)} đề thi thử có sẵn")
    for row_start in range(0, len(exams), 2):
        cols = st.columns(2)
        for col, ex in zip(cols, exams[row_start : row_start + 2]):
            best = _best_for_exam(hist, ex["id"])
            best_txt = f"Cao nhất: **{float(best['score10']):.2f}/10** ({best['correct']}/{best['total']})" if best else "Chưa làm"
            with col:
                with st.container(border=True):
                    badge = ex.get("badge", "")
                    st.markdown(
                        f'<div class="cnxh-qmeta">'
                        f'<span class="cnxh-badge cnxh-badge-exam">{html.escape(badge)}</span>'
                        f' <span class="cnxh-badge cnxh-badge-soft">{len(ex.get("ids", []))} câu · {ex.get("time", 50)} phút</span>'
                        f"</div>",
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"#### {ex['name']}")
                    st.caption(ex.get("desc", ""))
                    st.markdown(best_txt)
                    if st.button("Bắt đầu thi", type="primary", key=f"ex_start_{ex['id']}", use_container_width=True):
                        _start_exam(data, ex["id"], ex["name"], ex.get("ids", []), int(ex.get("time", 50)))

    st.write("")

    # Custom random exam
    with st.expander("Tạo đề thi thử ngẫu nhiên"):
        c1, c2 = st.columns(2)
        with c1:
            n_q = st.slider("Số câu hỏi", min_value=10, max_value=min(80, len(core_qs)), value=40, step=5, key="ex_cust_n")
        with c2:
            t_min = st.slider("Thời gian làm bài (phút)", min_value=10, max_value=90, value=50, step=5, key="ex_cust_t")
        sel_chs = st.multiselect(
            "Chọn chương",
            options=[c["id"] for c in chapters],
            default=[c["id"] for c in chapters],
            format_func=lambda cid: next((c["short"] for c in chapters if c["id"] == cid), f"Ch.{cid}"),
            key="ex_cust_chs",
        )
        pool = [q["id"] for q in core_qs if q.get("ch") in sel_chs]
        st.caption(f"Ngân hàng khả dụng: **{len(pool)}** câu.")
        if st.button("Tạo đề & bắt đầu thi", disabled=not pool, key="ex_cust_go"):
            chosen = list(pool)
            random.shuffle(chosen)
            _start_exam(data, "custom", f"Đề ngẫu nhiên {min(n_q, len(chosen))} câu", chosen[:n_q], t_min)


def _render_active_exam(data: dict[str, Any], state: dict[str, Any]) -> None:
    by_id = data["_by_id"]
    ch_map = data["_ch_map"]
    q_ids = state["q_ids"]
    total = len(q_ids)
    answers: dict[int, int] = state["answers"]
    flagged: set[int] = set(state.get("flagged", []))

    elapsed = time.time() - state["start_ts"]
    remaining = max(0.0, state["duration_sec"] - elapsed)
    if remaining <= 0:
        _finalize_exam(data, state, auto=True)
        st.rerun()
        return

    cur = max(0, min(total - 1, int(state.get("cur_idx", 0))))
    state["cur_idx"] = cur

    # Header bar
    h1, h2, h3 = st.columns([2.6, 1.2, 1.2])
    with h1:
        st.markdown(f"### {state['name']}")
        st.caption(f"Đã chọn: **{len(answers)}/{total}** câu · Gắn cờ: **{len(flagged)}**")
    with h2:
        warn_cls = "cnxh-timer-low" if remaining < 300 else "cnxh-timer"
        st.markdown(
            f'<div class="{warn_cls}">{svg_icon("clock", 15)}<span>Còn lại: {_fmt_mmss(remaining)}</span></div>',
            unsafe_allow_html=True,
        )
    with h3:
        if st.button("Nộp bài", type="primary", key="ex_submit_top", use_container_width=True):
            _finalize_exam(data, state, auto=False)
            st.rerun()

    st.progress(len(answers) / total if total else 0.0)

    # Current question
    qid = q_ids[cur]
    q = by_id[qid]
    order = state["opt_orders"][cur]
    opts = q.get("o", [])
    ch_short = ch_map.get(q.get("ch"), {}).get("short", f"Ch.{q.get('ch', '')}")

    with st.container(border=True):
        top_l, top_r = st.columns([3.8, 1.2])
        with top_l:
            st.markdown(
                f'<div class="cnxh-qmeta"><b>Câu {cur + 1}/{total}</b> · '
                f'<span class="cnxh-badge cnxh-badge-ch">{html.escape(ch_short)}</span> '
                f"{format_tags_html(q)}</div>",
                unsafe_allow_html=True,
            )
        with top_r:
            is_flag = cur in flagged
            if st.button(
                "Đã gắn cờ" if is_flag else "Gắn cờ",
                key=f"ex_flag_{cur}",
                use_container_width=True,
            ):
                if is_flag:
                    flagged.remove(cur)
                else:
                    flagged.add(cur)
                state["flagged"] = sorted(flagged)
                st.rerun()

        st.markdown(f'<div class="cnxh-qtext">{html.escape(q.get("q", ""))}</div>', unsafe_allow_html=True)

        current_choice = answers.get(cur)
        radio_index = order.index(current_choice) if current_choice in order else None
        selected_disp = st.radio(
            "Chọn một đáp án:",
            options=list(range(len(order))),
            index=radio_index,
            format_func=lambda di: f"{LETTERS[di] if di < len(LETTERS) else di + 1}. {opts[order[di]]}",
            key=f"ex_radio_{state['start_ts']}_{cur}",
        )
        if selected_disp is not None:
            chosen_orig = order[selected_disp]
            if answers.get(cur) != chosen_orig:
                answers[cur] = chosen_orig
                st.rerun()

    # Prev / Next / Submit row
    n1, n2, n3 = st.columns([1.2, 1.6, 1.2])
    with n1:
        if st.button("← Câu trước", disabled=(cur == 0), key="ex_prev", use_container_width=True):
            state["cur_idx"] = cur - 1
            st.rerun()
    with n2:
        unanswered = total - len(answers)
        if unanswered > 0:
            st.caption(f"Còn **{unanswered}** câu chưa chọn đáp án.")
        else:
            st.caption("Bạn đã chọn đủ tất cả các câu.")
    with n3:
        if cur < total - 1:
            if st.button("Câu tiếp →", key="ex_next", use_container_width=True):
                state["cur_idx"] = cur + 1
                st.rerun()
        else:
            if st.button("Nộp bài ngay", type="primary", key="ex_submit_end", use_container_width=True):
                _finalize_exam(data, state, auto=False)
                st.rerun()

    # Question navigator grid
    with st.expander("Bảng điều hướng câu hỏi", expanded=True):
        per_row = 10
        for row_start in range(0, total, per_row):
            cols = st.columns(per_row)
            for col, idx in zip(cols, range(row_start, min(total, row_start + per_row))):
                mark = "★" if idx in flagged else ("•" if idx in answers else "")
                label = f"{idx + 1}{mark}"
                btn_type = "primary" if idx == cur else "secondary"
                with col:
                    if st.button(label, key=f"ex_nav_{idx}", type=btn_type, use_container_width=True):
                        state["cur_idx"] = idx
                        st.rerun()
        st.caption("Ký hiệu: `•` đã trả lời · `★` gắn cờ xem lại · tô đậm = câu hiện tại")

    if st.button("Hủy bài thi đang làm", key="ex_abort"):
        st.session_state.pop("exam_state", None)
        st.rerun()


def _render_result(data: dict[str, Any], state: dict[str, Any]) -> None:
    by_id = data["_by_id"]
    ch_map = data["_ch_map"]
    q_ids = state["q_ids"]
    answers = state["answers"]
    flagged = set(state.get("flagged", []))
    total = len(q_ids)
    correct_n = sum(1 for i, qid in enumerate(q_ids) if answers.get(i) == by_id[qid]["a"])
    score10 = (correct_n / total * 10) if total else 0.0
    elapsed = min(state["duration_sec"], max(0, (state.get("finished_ts") or time.time()) - state["start_ts"]))

    st.title(f"Kết quả: {state['name']}")
    if state.get("auto_submitted"):
        st.warning("Hết thời gian làm bài — hệ thống đã tự động nộp bài.")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Điểm (thang 10)", f"{score10:.2f}")
    c2.metric("Số câu đúng", f"{correct_n}/{total}")
    c3.metric("Tỷ lệ đúng", f"{correct_n / total * 100:.1f}%" if total else "0%")
    c4.metric("Thời gian làm", _fmt_mmss(elapsed))

    b1, b2 = st.columns([1.2, 1.2])
    with b1:
        if st.button("Quay về danh sách đề", type="primary", use_container_width=True, key="ex_back_lobby"):
            st.session_state.pop("exam_state", None)
            st.rerun()
    with b2:
        if st.button("Thi lại đề này", use_container_width=True, key="ex_retry"):
            _start_exam(data, state["id"], state["name"], q_ids, max(1, state["duration_sec"] // 60))

    # Chapter breakdown
    ch_stats: dict[int, list[int]] = {}
    for i, qid in enumerate(q_ids):
        ch_id = int(by_id[qid].get("ch", 0))
        rec = ch_stats.setdefault(ch_id, [0, 0])
        rec[0] += 1
        if answers.get(i) == by_id[qid]["a"]:
            rec[1] += 1

    st.subheader("Phân tích theo chương")
    st.dataframe(
        [
            {
                "Chương": ch_map.get(cid, {}).get("short", f"Ch.{cid}"),
                "Đúng / Tổng": f"{ok}/{n}",
                "Tỷ lệ": f"{ok / n * 100:.0f}%" if n else "—",
            }
            for cid, (n, ok) in sorted(ch_stats.items())
        ],
        use_container_width=True,
        hide_index=True,
    )

    # Filterable review
    st.subheader("Xem lại đáp án & lời giải")
    mode = st.radio(
        "Lọc câu hỏi",
        options=["Tất cả", "Chỉ câu sai / bỏ trống", "Câu gắn cờ"],
        horizontal=True,
        key="ex_res_filter",
    )

    shown = 0
    for i, qid in enumerate(q_ids):
        q = by_id[qid]
        chosen = answers.get(i)
        is_ok = chosen == q["a"]
        if mode == "Chỉ câu sai / bỏ trống" and is_ok:
            continue
        if mode == "Câu gắn cờ" and i not in flagged:
            continue
        shown += 1
        order = state["opt_orders"][i]
        opts = q.get("o", [])
        status_txt = "✓ Đúng" if is_ok else ("✗ Sai" if chosen is not None else "○ Bỏ trống")
        flag_txt = " · ★ Gắn cờ" if i in flagged else ""
        with st.expander(f"Câu {i + 1} [{status_txt}{flag_txt}] — {q.get('q', '')[:90]}", expanded=(not is_ok and shown <= 5)):
            st.markdown(f"**{q.get('q', '')}**")
            for di, oi in enumerate(order):
                letter = LETTERS[di] if di < len(LETTERS) else str(di + 1)
                if oi == q["a"]:
                    cls = "cnxh-opt cnxh-opt-ok"
                    mark_html = svg_icon("check", 14) + " "
                elif oi == chosen:
                    cls = "cnxh-opt cnxh-opt-bad"
                    mark_html = svg_icon("x", 14) + " "
                else:
                    cls = "cnxh-opt cnxh-opt-dim"
                    mark_html = ""
                st.markdown(f'<div class="{cls}"><span><b>{mark_html}{letter}.</b> {html.escape(opts[oi])}</span></div>', unsafe_allow_html=True)
            if q.get("e"):
                st.info(q["e"])
            if q.get("r"):
                st.caption(f"Nguồn: {q['r']}")

    if shown == 0:
        st.caption("Không có câu nào khớp bộ lọc này.")


def render_exam(data: dict[str, Any]) -> None:
    state = st.session_state.get("exam_state")
    if not state:
        _render_lobby(data)
    elif state.get("submitted"):
        _render_result(data, state)
    else:
        _render_active_exam(data, state)
