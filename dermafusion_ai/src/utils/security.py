"""Security utilities — safe file handling and basic access control."""

from __future__ import annotations

import hashlib
import re
import secrets
import unicodedata
from datetime import datetime, timezone
from pathlib import Path


# ── Safe filenames ────────────────────────────────────────────────────────

_UNSAFE_RE = re.compile(r"[^\w\-.]")


def safe_filename(original: str, *, prefix: str = "") -> str:
    """Return a filesystem-safe filename derived from *original*.

    - Unicode is NFKD-normalized then ASCII-folded.
    - Unsafe characters are replaced with ``_``.
    - A short random suffix ensures uniqueness.
    - An optional *prefix* (e.g. patient ID) is prepended.
    """
    name = unicodedata.normalize("NFKD", original).encode("ascii", "ignore").decode()
    name = _UNSAFE_RE.sub("_", name).strip("_")
    if not name:
        name = "file"
    stem = Path(name).stem[:80]
    ext = Path(name).suffix.lower()
    token = secrets.token_hex(4)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    parts = [p for p in [prefix, ts, stem, token] if p]
    return "_".join(parts) + ext


def hash_ip(ip: str) -> str:
    """Return a one-way SHA-256 hash of an IP address (privacy measure)."""
    return hashlib.sha256(ip.encode()).hexdigest()[:16]


# ── Path traversal guard ─────────────────────────────────────────────────

def is_safe_path(base: Path, target: Path) -> bool:
    """Check that *target* resolves inside *base* (no traversal)."""
    try:
        target.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


# ── Simple role-based access (prototype) ─────────────────────────────────

ROLES = {"admin", "clinician", "researcher", "viewer"}
_ROLE_PERMISSIONS: dict[str, set[str]] = {
    "admin": {
        "patient:create", "patient:read", "patient:update", "patient:delete",
        "analysis:run", "report:generate", "settings:manage", "data:export",
    },
    "clinician": {
        "patient:create", "patient:read", "patient:update",
        "analysis:run", "report:generate",
    },
    "researcher": {
        "patient:read", "analysis:run", "report:generate",
    },
    "viewer": {
        "patient:read",
    },
}


def has_permission(role: str, permission: str) -> bool:
    """Check whether *role* has *permission*.

    In this prototype every Streamlit session defaults to ``admin``.
    A production deployment must integrate proper authentication.
    """
    perms = _ROLE_PERMISSIONS.get(role, set())
    return permission in perms


def generate_patient_id() -> str:
    """Generate a unique patient identifier in the format DF-NNNNNN."""
    return f"DF-{secrets.randbelow(1_000_000):06d}"
