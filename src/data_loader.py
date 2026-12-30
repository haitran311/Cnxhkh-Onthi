"""Load and query the CNXHKH (SP1035) bank directly from data.js."""
from __future__ import annotations

import json
import random
import re
import unicodedata
from pathlib import Path
from typing import Any

import streamlit as st

LETTERS = "ABCD"

TAG_MAP: dict[str, str] = {
    "lms": "BK-LMS 10/10",
    "lms_intro": "Giới thiệu môn",
    "hk211_9h": "HK211 · 9h",
    "hk211_7h": "HK211 · 7h",
    "de202": "Đề 202",
    "de02": "Đề 02",
    "de1714": "Đề 1714 · HK253",
    "nh150": "150 câu",
    "ot215": "215 câu cũ",
    "vd": "Vận dụng",
    "cdr_moi": "CĐR mới · Tự soạn GT",
    "sp": "SP1035 cũ",
    "gt": "Đối chiếu GT",
    "mr": "Mở rộng",
}

SOURCE_OPTIONS: dict[str, str] = {
    "all": "Tất cả nguồn",
    "de1714": "Đề CK HK253 · Mã đề 1714",
    "lms": "BK-LMS 10/10",
    "hk211_9h": "Đề HK211 · 9h",
    "hk211_7h": "Đề HK211 · 7h",
    "de202": "Đề cuối kì 202",
    "de02": "Đề 02 bổ sung",
    "nh150": "Tuyển tập 150 câu",
    "ot215": "215 câu ôn tập cũ",
    "vd": "Vận dụng – tình huống",
    "cdr_moi": "CĐR mới · Tự soạn GT",
    "sp": "SP1035 cũ",
    "lms_intro": "Giới thiệu môn",
}

STATUS_OPTIONS: dict[str, str] = {
    "all": "Tất cả trạng thái",
    "new": "Chưa làm",
    "wrong": "Đang sai",
    "bm": "Đã đánh dấu",
    "rv": "Sai hoặc đánh dấu",
    "nm": "Chưa thuộc",
    "weak": "Từng làm sai",
}

_SLIDE_DATA_PATH = Path(__file__).resolve().parent.parent / "data_slide.json"
_DATA_PATH = Path(__file__).resolve().parent.parent / "data.js"


def parse_data_js(raw: str) -> dict[str, Any]:
    """Strip the window.CNXH_DATA assignment from data.js and parse JSON."""
    text = raw.strip()
    text = re.sub(r"^window\.CNXH_DATA\s*=\s*", "", text, count=1)
    if text.endswith(";"):
        text = text[:-1].rstrip()
    return json.loads(text)


@st.cache_data(show_spinner=False)
def _load_data_cached(target_str: str, file_sig: tuple[int, int]) -> dict[str, Any]:
    """Cached reader keyed by resolved file path and (size, mtime_ns)."""
    del file_sig  # used solely as cache invalidation key
    target = Path(target_str)
    raw = target.read_text(encoding="utf-8")
    data = json.loads(raw) if target.suffix.lower() == ".json" else parse_data_js(raw)

    # Precompute quick lookup indexes (copy-safe plain dicts/lists for caching)
    by_id: dict[str, dict[str, Any]] = {}
    for q in data.get("qs", []):
        by_id[q["id"]] = q
    data["_by_id"] = by_id
    data["_valid_ids"] = set(by_id.keys())
    data["_ch_map"] = {c["id"]: c for c in data.get("chapters", [])}
    return data


def load_data(path: str | None = None) -> dict[str, Any]:
    """Read and cache question bank and theory data (auto-invalidates when file changes)."""
    if path is not None:
        target = Path(path)
    elif _SLIDE_DATA_PATH.exists():
        target = _SLIDE_DATA_PATH
    else:
        target = _DATA_PATH

    st_stat = target.stat()
    return _load_data_cached(str(target), (st_stat.st_size, st_stat.st_mtime_ns))


def fold_vi(text: str) -> str:
    """Lowercase and strip Vietnamese diacritics for fuzzy search and slugs."""
    s = str(text or "").lower()
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return s.replace("đ", "d")


def option_order(q: dict[str, Any], shuffle: bool = True, seed: int | None = None) -> list[int]:
    """Return display order of option indices, preserving order when fixed or True/False."""
    opts = q.get("o") or []
    idx = list(range(len(opts)))
    if not shuffle or q.get("f") or len(opts) <= 2:
        return idx
    rng = random.Random(seed) if seed is not None else random
    rng.shuffle(idx)
    return idx


def tag_labels(q: dict[str, Any]) -> list[str]:
    """Return human-readable Vietnamese badge labels for a question."""
    labels: list[str] = []
    for tag in q.get("g") or []:
        label = TAG_MAP.get(tag)
        if label and label not in labels:
            labels.append(label)
    return labels


def format_tags_html(q: dict[str, Any]) -> str:
    """Render compact badge HTML spans for question tags."""
    out: list[str] = []
    for tag in q.get("g") or []:
        label = TAG_MAP.get(tag)
        if not label:
            continue
        if tag == "lms":
            cls = "cnxh-badge cnxh-badge-lms"
        elif tag in ("hk211_9h", "hk211_7h", "de202", "de02", "de1714"):
            cls = "cnxh-badge cnxh-badge-exam"
        elif tag == "vd":
            cls = "cnxh-badge cnxh-badge-vd"
        elif tag == "cdr_moi":
            cls = "cnxh-badge cnxh-badge-cdr"
        else:
            cls = "cnxh-badge cnxh-badge-soft"
        out.append(f'<span class="{cls}">{label}</span>')
    return " ".join(out)


def filter_questions(
    qs: list[dict[str, Any]],
    prog: dict[str, Any],
    sec_indices: set[int] | None = None,
    src: str = "all",
    status: str = "all",
    exclude_mr: bool = False,
) -> list[dict[str, Any]]:
    """Filter questions matching chapter/section, source, status, and extension flags."""
    st_map = prog.get("st", {})
    wrong_set = set(prog.get("wrong", []))
    mast_set = set(prog.get("mast", []))
    bm_set = set(prog.get("bm", []))

    result: list[dict[str, Any]] = []
    for q in qs:
        if sec_indices is not None and q.get("s") not in sec_indices:
            continue
        tags = q.get("g") or []
        if exclude_mr and "mr" in tags:
            continue
        if src != "all" and src not in tags:
            continue

        qid = q["id"]
        rec = st_map.get(qid)
        if status == "new" and rec:
            continue
        if status == "wrong" and qid not in wrong_set:
            continue
        if status == "bm" and qid not in bm_set:
            continue
        if status == "rv" and (qid not in wrong_set and qid not in bm_set):
            continue
        if status == "nm" and qid in mast_set:
            continue
        if status == "weak" and rec and rec[1] == rec[0]:
            continue
        result.append(q)
    return result


def get_core_questions(qs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return questions belonging to core chapters 1..7."""
    return [q for q in qs if 1 <= int(q.get("ch", 0)) <= 7]


def level_badge(lv: int) -> str:
    """Return concise Vietnamese label for chapter/section weight."""
    if lv == 3:
        return "4h LT · Trọng tâm"
    if lv == 2:
        return "3h LT · Cốt lõi"
    if lv == 1:
        return "2h LT · Nền tảng"
    return "Thông tin môn"
