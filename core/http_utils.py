"""
Shared HTTP security, payload validation, and static-path utilities for WikiSyllabus.
Used consistently across app.py (Toolforge / Docker) and api/ (Vercel Serverless).
"""

import json
import os
import re
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple

MAX_REQUEST_BYTES = 512 * 1024  # 512 KB cap
LANG_CODE_RE = re.compile(r"^[a-z0-9\-]{1,16}$")

SECURITY_HEADERS: Tuple[Tuple[str, str], ...] = (
    ("X-Content-Type-Options", "nosniff"),
    ("X-Frame-Options", "SAMEORIGIN"),
    ("Referrer-Policy", "strict-origin-when-cross-origin"),
    ("Permissions-Policy", "camera=(), microphone=(), geolocation=()"),
)


def sanitize_lang_code(value: Any, default: str = "en") -> str:
    """Validates and normalizes a Wikipedia language code (e.g. 'hi', 'en', 'zh-yue')."""
    if not isinstance(value, str):
        return default
    cleaned = value.strip().lower()
    if LANG_CODE_RE.match(cleaned):
        return cleaned
    return default


def parse_content_length(header_value: Optional[str]) -> Tuple[bool, int, str]:
    """
    Validates HTTP Content-Length header safely.
    Returns (is_valid, length_or_status_code, error_message).
    When is_valid is False, the second element is the HTTP status code (400 or 413).
    """
    if header_value is None or str(header_value).strip() == "":
        return True, 0, ""
    try:
        length = int(str(header_value).strip())
    except ValueError:
        return False, 400, "Invalid Content-Length header."
    if length < 0:
        return False, 400, "Invalid negative Content-Length header."
    if length > MAX_REQUEST_BYTES:
        return False, 413, "Payload too large. Maximum allowed size is 512 KB."
    return True, length, ""


def parse_process_payload(raw_bytes: bytes) -> Tuple[bool, int, Dict[str, Any]]:
    """
    Safely parses and validates POST /api/process JSON body.
    Returns (ok, status_code, data_or_error_body).
    """
    try:
        decoded = raw_bytes.decode("utf-8")
        data = json.loads(decoded)
    except (UnicodeDecodeError, json.JSONDecodeError):
        return False, 400, {
            "success": False,
            "error": "Invalid JSON request body.",
        }

    if not isinstance(data, dict):
        return False, 400, {
            "success": False,
            "error": "JSON body must be an object.",
        }

    raw_syllabus = (
        data.get("syllabus_text")
        or data.get("syllabus")
        or data.get("text")
        or data.get("raw_text")
        or ""
    )
    if not isinstance(raw_syllabus, str):
        return False, 400, {
            "success": False,
            "error": "Syllabus text must be a string.",
        }

    syllabus = raw_syllabus.strip()
    if not syllabus:
        return False, 400, {
            "success": False,
            "error": "Syllabus content is required. Please paste syllabus text or upload an image/PDF.",
        }

    target_lang = sanitize_lang_code(data.get("target_lang") or data.get("lang"), default="en")
    fallback_lang = sanitize_lang_code(data.get("fallback_lang"), default="en")
    cross_lang = sanitize_lang_code(data.get("cross_lang") or data.get("cross_check_lang"), default="es")

    raw_compared = data.get("compared_langs") or data.get("comparison_langs") or []
    if isinstance(raw_compared, str):
        raw_compared = [c.strip() for c in raw_compared.split(",") if c.strip()]
    compared_langs: List[str] = []
    if isinstance(raw_compared, list):
        for item in raw_compared[:10]:
            if isinstance(item, str):
                code = item.strip().lower()
                if LANG_CODE_RE.match(code) and code not in compared_langs:
                    compared_langs.append(code)

    use_pivot = data.get("use_pivot", True)
    if isinstance(use_pivot, str):
        use_pivot = use_pivot.strip().lower() not in ("false", "0", "no")
    else:
        use_pivot = bool(use_pivot)

    try:
        page = int(data.get("page", 1))
    except (TypeError, ValueError):
        page = 1
    page = max(1, page)

    try:
        page_size = int(data.get("page_size", 30))
    except (TypeError, ValueError):
        page_size = 30
    page_size = max(5, min(50, page_size))

    return True, 200, {
        "raw_text": syllabus,
        "target_lang": target_lang,
        "fallback_lang": fallback_lang,
        "cross_lang": cross_lang,
        "compared_langs": compared_langs,
        "use_pivot": use_pivot,
        "page": page,
        "page_size": page_size,
    }


def resolve_safe_static_path(static_dir: str, url_path: str) -> Optional[str]:
    """
    Safely resolves a requested URL path inside static_dir.
    Blocks directory traversal attempts (e.g. '/../app.py', '%2e%2e/app.py') and symlinks escaping static_dir.
    """
    unquoted = urllib.parse.unquote(url_path or "")
    if "\x00" in unquoted:
        return None
    rel_parts = [part for part in unquoted.split("/") if part]
    if any(part in (".", "..") for part in rel_parts):
        return None

    real_root = os.path.realpath(static_dir)
    candidate = os.path.realpath(os.path.join(real_root, *rel_parts)) if rel_parts else real_root
    if candidate != real_root and not candidate.startswith(real_root + os.sep):
        return None
    if os.path.isfile(candidate):
        return candidate
    return None


def guess_content_type(file_path: str) -> str:
    """Returns appropriate Content-Type header for served static files."""
    lower = file_path.lower()
    if lower.endswith(".html"):
        return "text/html; charset=utf-8"
    if lower.endswith(".css"):
        return "text/css; charset=utf-8"
    if lower.endswith(".js"):
        return "application/javascript; charset=utf-8"
    if lower.endswith(".json"):
        return "application/json; charset=utf-8"
    if lower.endswith(".svg"):
        return "image/svg+xml"
    if lower.endswith(".png"):
        return "image/png"
    if lower.endswith(".ico"):
        return "image/x-icon"
    if lower.endswith(".jpg") or lower.endswith(".jpeg"):
        return "image/jpeg"
    if lower.endswith(".txt"):
        return "text/plain; charset=utf-8"
    return "application/octet-stream"
