"""User progress data model, compatible with original app.js JSON backups."""
from __future__ import annotations

import hashlib
import time
from datetime import datetime
from typing import Any


def today_key() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def now_ms() -> int:
    return int(time.time() * 1000)


def empty_progress() -> dict[str, Any]:
    return {
        "upd": 0,
        "st": {},
        "wrong": [],
        "mast": [],
        "bm": [],
        "hist": [],
        "daily": {"day": today_key(), "n": 0},
        "cdr_done": [],
    }


def normalize_progress(obj: Any, valid_ids: set[str] | None = None) -> dict[str, Any]:
    """Validate and normalize a loaded progress dict (from Gist or JSON import)."""
    base = empty_progress()
    if not isinstance(obj, dict):
        return base

    raw_st = obj.get("st")
    st_clean: dict[str, list[int]] = {}
    if isinstance(raw_st, dict):
        for qid, val in raw_st.items():
            if valid_ids is not None and qid not in valid_ids:
                continue
            if isinstance(val, (list, tuple)) and len(val) >= 3:
                try:
                    st_clean[str(qid)] = [max(0, int(val[0])), max(0, int(val[1])), max(0, int(val[2]))]
                except (TypeError, ValueError):
                    continue

    def _clean_ids(key: str) -> list[str]:
        items = obj.get(key)
        if not isinstance(items, list):
            return []
        seen: set[str] = set()
        out: list[str] = []
        for x in items:
            s = str(x)
            if (valid_ids is not None and s not in valid_ids) or s in seen:
                continue
            seen.add(s)
            out.append(s)
        return out

    raw_hist = obj.get("hist")
    hist_clean = [h for h in raw_hist if isinstance(h, dict)] if isinstance(raw_hist, list) else []

    raw_daily = obj.get("daily")
    if isinstance(raw_daily, dict) and raw_daily.get("day"):
        try:
            daily_clean = {"day": str(raw_daily["day"]), "n": max(0, int(raw_daily.get("n", 0)))}
        except (TypeError, ValueError):
            daily_clean = {"day": today_key(), "n": 0}
    else:
        daily_clean = {"day": today_key(), "n": 0}

    raw_cdr = obj.get("cdr_done")
    cdr_clean: list[str] = []
    if isinstance(raw_cdr, list):
        seen_c: set[str] = set()
        for c in raw_cdr:
            sc = str(c)
            if sc not in seen_c:
                seen_c.add(sc)
                cdr_clean.append(sc)

    try:
        upd = int(obj.get("upd", 0) or 0)
    except (TypeError, ValueError):
        upd = 0

    return {
        "upd": upd,
        "st": st_clean,
        "wrong": _clean_ids("wrong"),
        "mast": _clean_ids("mast"),
        "bm": _clean_ids("bm"),
        "hist": hist_clean[:100],
        "daily": daily_clean,
        "cdr_done": cdr_clean,
    }


def _bump_daily(prog: dict[str, Any]) -> None:
    tk = today_key()
    daily = prog.get("daily")
    if not isinstance(daily, dict) or daily.get("day") != tk:
        prog["daily"] = {"day": tk, "n": 1}
    else:
        daily["n"] = int(daily.get("n", 0)) + 1


def record_answer(prog: dict[str, Any], qid: str, is_correct: bool) -> list[int]:
    """Update question stats, wrong queue (remove after 2 consecutive correct), and daily count."""
    st_map = prog.setdefault("st", {})
    rec = list(st_map.get(qid, [0, 0, 0]))
    rec[0] += 1
    if is_correct:
        rec[1] += 1
        rec[2] += 1
    else:
        rec[2] = 0
    st_map[qid] = rec

    wrong = list(prog.get("wrong", []))
    mast = list(prog.get("mast", []))
    if not is_correct:
        if qid not in wrong:
            wrong.append(qid)
        if qid in mast:
            mast.remove(qid)
    elif qid in wrong and rec[2] >= 2:
        wrong.remove(qid)

    prog["wrong"] = wrong
    prog["mast"] = mast
    _bump_daily(prog)
    prog["upd"] = now_ms()
    return rec


def toggle_bookmark(prog: dict[str, Any], qid: str) -> bool:
    """Toggle bookmark flag for a question. Returns new state."""
    bm = list(prog.get("bm", []))
    if qid in bm:
        bm.remove(qid)
        state = False
    else:
        bm.append(qid)
        state = True
    prog["bm"] = bm
    prog["upd"] = now_ms()
    return state


def toggle_mastered(prog: dict[str, Any], qid: str) -> bool:
    """Toggle mastered flag for a question. Returns new state."""
    mast = list(prog.get("mast", []))
    if qid in mast:
        mast.remove(qid)
        state = False
    else:
        mast.append(qid)
        state = True
    prog["mast"] = mast
    prog["upd"] = now_ms()
    return state


def remove_from_wrong(prog: dict[str, Any], qid: str) -> None:
    """Manually remove a question from the wrong queue."""
    wrong = list(prog.get("wrong", []))
    if qid in wrong:
        wrong.remove(qid)
        prog["wrong"] = wrong
        prog["upd"] = now_ms()


def toggle_cdr(prog: dict[str, Any], key: str, value: bool | None = None) -> bool:
    """Set or toggle a CDR checklist item key ('ch:idx')."""
    done = list(prog.get("cdr_done", []))
    target = (key not in done) if value is None else bool(value)
    if target and key not in done:
        done.append(key)
    elif not target and key in done:
        done.remove(key)
    prog["cdr_done"] = done
    prog["upd"] = now_ms()
    return target


def add_exam_history(prog: dict[str, Any], entry: dict[str, Any]) -> None:
    """Prepend an exam attempt summary to history (keep latest 100)."""
    hist = list(prog.get("hist", []))
    hist.insert(0, entry)
    prog["hist"] = hist[:100]
    prog["upd"] = now_ms()


def has_meaningful_progress(prog: dict[str, Any]) -> bool:
    """Return True if progress contains any user activity worth migrating."""
    return bool(
        prog.get("st")
        or prog.get("wrong")
        or prog.get("mast")
        or prog.get("bm")
        or prog.get("hist")
        or prog.get("cdr_done")
    )


def hash_pin(profile_slug: str, pin: str) -> str:
    """Compute SHA-256 hash of profile PIN salted with the profile slug."""
    payload = f"cnxh_sp1035:{profile_slug}:{pin}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def strip_auth_metadata(obj: dict[str, Any]) -> dict[str, Any]:
    """Return a clean export dict matching the original web app JSON format."""
    return {k: v for k, v in obj.items() if k != "_auth"}
