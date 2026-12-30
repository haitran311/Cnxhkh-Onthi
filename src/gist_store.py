"""Multi-profile progress persistence using a single shared GitHub Secret Gist."""
from __future__ import annotations

import json
import re
from typing import Any

import requests
import streamlit as st

from src.data_loader import fold_vi
from src.progress import (
    empty_progress,
    has_meaningful_progress,
    hash_pin,
    normalize_progress,
    strip_auth_metadata,
)

GITHUB_API_BASE = "https://api.github.com"
REQUEST_TIMEOUT = 10


def get_gist_config() -> tuple[str | None, str | None]:
    """Safely retrieve GITHUB_TOKEN and GIST_ID from st.secrets."""
    try:
        token = st.secrets.get("GITHUB_TOKEN")
        gist_id = st.secrets.get("GIST_ID")
    except Exception:
        return None, None
    token_s = str(token).strip() if token else ""
    gist_s = str(gist_id).strip() if gist_id else ""
    if not token_s or not gist_s:
        return None, None
    if "your_token_here" in token_s or "your_secret_gist_id_here" in gist_s:
        return None, None
    return token_s, gist_s


def is_gist_configured() -> bool:
    token, gist_id = get_gist_config()
    return bool(token and gist_id)


def slugify_profile(name: str) -> str:
    """Normalize a display profile name into a safe filename slug."""
    folded = fold_vi(name).strip()
    cleaned = re.sub(r"[^a-z0-9_-]+", "-", folded)
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-_")
    return cleaned[:32]


def profile_filename(slug: str) -> str:
    return f"progress_{slug}.json"


def _headers(token: str) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def fetch_gist(token: str, gist_id: str) -> dict[str, Any]:
    """Fetch Gist metadata and files from GitHub REST API."""
    url = f"{GITHUB_API_BASE}/gists/{gist_id}"
    resp = requests.get(url, headers=_headers(token), timeout=REQUEST_TIMEOUT)
    if resp.status_code == 401:
        raise RuntimeError("GITHUB_TOKEN không hợp lệ hoặc đã hết hạn.")
    if resp.status_code == 404:
        raise RuntimeError("Không tìm thấy Gist theo GIST_ID đã cấu hình.")
    if not resp.ok:
        raise RuntimeError(f"Lỗi GitHub API ({resp.status_code}): {resp.text[:200]}")
    return resp.json()


def _read_gist_file_content(file_obj: dict[str, Any], token: str) -> str:
    """Read full file content from a Gist file object, handling truncation."""
    if not file_obj.get("truncated") and file_obj.get("content") is not None:
        return str(file_obj["content"])
    raw_url = file_obj.get("raw_url")
    if not raw_url:
        return str(file_obj.get("content") or "")
    resp = requests.get(raw_url, headers=_headers(token), timeout=REQUEST_TIMEOUT)
    if not resp.ok:
        raise RuntimeError(f"Không tải được nội dung đầy đủ từ Gist ({resp.status_code}).")
    return resp.text


def _patch_profile_file(token: str, gist_id: str, filename: str, content: str) -> None:
    """Update only a single profile JSON file inside the shared Gist."""
    url = f"{GITHUB_API_BASE}/gists/{gist_id}"
    payload = {"files": {filename: {"content": content}}}
    resp = requests.patch(url, headers=_headers(token), json=payload, timeout=REQUEST_TIMEOUT)
    if resp.status_code == 401:
        raise RuntimeError("GITHUB_TOKEN không hợp lệ hoặc thiếu quyền 'gist'.")
    if resp.status_code == 404:
        raise RuntimeError("Không tìm thấy Gist để cập nhật.")
    if not resp.ok:
        raise RuntimeError(f"Không lưu được lên Gist ({resp.status_code}): {resp.text[:200]}")


def _serialize_profile(display_name: str, pin_hash: str, prog: dict[str, Any]) -> str:
    payload = strip_auth_metadata(prog)
    payload["_auth"] = {
        "name": display_name.strip(),
        "pin_hash": pin_hash,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def validate_profile_inputs(name: str, pin: str) -> tuple[bool, str, str]:
    """Validate profile name and PIN. Returns (ok, error_or_empty, slug)."""
    slug = slugify_profile(name)
    if len(slug) < 2:
        return False, "Tên hồ sơ phải có ít nhất 2 ký tự chữ hoặc số.", ""
    pin_clean = pin.strip()
    if len(pin_clean) < 4 or len(pin_clean) > 8:
        return False, "Mã PIN cần từ 4 đến 8 ký tự.", ""
    return True, "", slug


def login_or_create_profile(
    name: str,
    pin: str,
    valid_ids: set[str],
    current_guest_prog: dict[str, Any] | None = None,
) -> tuple[bool, str, dict[str, Any] | None, bool, str, str]:
    """Authenticate an existing profile on Gist or create a new one.

    Returns: (ok, message, normalized_prog, created_new, slug, pin_hash)
    """
    ok, err, slug = validate_profile_inputs(name, pin)
    if not ok:
        return False, err, None, False, "", ""

    token, gist_id = get_gist_config()
    if not token or not gist_id:
        return False, "Chưa cấu hình GITHUB_TOKEN / GIST_ID trong Streamlit Secrets.", None, False, "", ""

    pin_hash = hash_pin(slug, pin.strip())
    fname = profile_filename(slug)

    try:
        gist = fetch_gist(token, gist_id)
        files = gist.get("files") or {}
        if fname in files:
            raw_text = _read_gist_file_content(files[fname], token)
            data = json.loads(raw_text)
            stored_auth = data.get("_auth") or {}
            stored_hash = str(stored_auth.get("pin_hash") or "")
            if stored_hash and stored_hash != pin_hash:
                return False, "Sai mã PIN cho hồ sơ này.", None, False, "", ""
            prog = normalize_progress(strip_auth_metadata(data), valid_ids)
            return True, f"Đã tải tiến trình hồ sơ '{name.strip()}' từ Gist.", prog, False, slug, pin_hash

        # Create new profile file, preserving guest progress if user already practiced
        if current_guest_prog and has_meaningful_progress(current_guest_prog):
            prog = normalize_progress(current_guest_prog, valid_ids)
        else:
            prog = empty_progress()
        content = _serialize_profile(name.strip(), pin_hash, prog)
        _patch_profile_file(token, gist_id, fname, content)
        return True, f"Đã tạo hồ sơ mới '{name.strip()}' và lưu lên Gist.", prog, True, slug, pin_hash
    except json.JSONDecodeError:
        return False, "Dữ liệu hồ sơ trên Gist bị lỗi định dạng JSON.", None, False, "", ""
    except requests.RequestException as exc:
        return False, f"Lỗi kết nối mạng tới GitHub: {exc}", None, False, "", ""
    except RuntimeError as exc:
        return False, str(exc), None, False, "", ""


def save_profile_to_gist(
    slug: str,
    display_name: str,
    pin_hash: str,
    prog: dict[str, Any],
) -> tuple[bool, str]:
    """Save a single profile's progress JSON to the configured Secret Gist."""
    token, gist_id = get_gist_config()
    if not token or not gist_id:
        return False, "Chưa cấu hình GitHub Gist."

    fname = profile_filename(slug)
    try:
        content = _serialize_profile(display_name, pin_hash, prog)
        _patch_profile_file(token, gist_id, fname, content)
        return True, "Đã đồng bộ tiến trình lên Gist."
    except requests.RequestException as exc:
        return False, f"Lỗi kết nối mạng: {exc}"
    except RuntimeError as exc:
        return False, str(exc)


def reload_profile_from_gist(
    slug: str,
    pin_hash: str,
    valid_ids: set[str],
) -> tuple[bool, str, dict[str, Any] | None]:
    """Re-fetch and verify a logged-in profile from Gist."""
    token, gist_id = get_gist_config()
    if not token or not gist_id:
        return False, "Chưa cấu hình GitHub Gist.", None

    fname = profile_filename(slug)
    try:
        gist = fetch_gist(token, gist_id)
        files = gist.get("files") or {}
        if fname not in files:
            return False, "Không tìm thấy file hồ sơ này trên Gist.", None
        raw_text = _read_gist_file_content(files[fname], token)
        data = json.loads(raw_text)
        stored_auth = data.get("_auth") or {}
        stored_hash = str(stored_auth.get("pin_hash") or "")
        if stored_hash and stored_hash != pin_hash:
            return False, "Mã PIN trên Gist đã thay đổi. Vui lòng đăng nhập lại.", None
        prog = normalize_progress(strip_auth_metadata(data), valid_ids)
        return True, "Đã tải lại tiến trình mới nhất từ Gist.", prog
    except json.JSONDecodeError:
        return False, "Dữ liệu trên Gist bị lỗi định dạng JSON.", None
    except requests.RequestException as exc:
        return False, f"Lỗi kết nối mạng: {exc}", None
    except RuntimeError as exc:
        return False, str(exc), None
