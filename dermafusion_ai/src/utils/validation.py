"""Input-validation helpers used across the application."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from PIL import Image

from config import ALLOWED_IMAGE_EXTENSIONS, MAX_UPLOAD_SIZE_MB


# ── Image validation ──────────────────────────────────────────────────────

class ImageValidationError(Exception):
    """Raised when an uploaded image fails validation."""


def validate_image_file(
    file_bytes: bytes,
    filename: str,
    *,
    max_size_mb: int = MAX_UPLOAD_SIZE_MB,
    allowed_extensions: set[str] = ALLOWED_IMAGE_EXTENSIONS,
) -> dict[str, Any]:
    """Validate an uploaded image and return basic metadata.

    Returns
    -------
    dict
        Keys: ``width``, ``height``, ``format``, ``file_size``, ``filename``.

    Raises
    ------
    ImageValidationError
        If the file is too large, has a disallowed extension, or is not a
        valid image.
    """
    # Extension check
    ext = Path(filename).suffix.lower()
    if ext not in allowed_extensions:
        raise ImageValidationError(
            f"Unsupported file extension '{ext}'. "
            f"Allowed: {', '.join(sorted(allowed_extensions))}"
        )

    # Size check
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > max_size_mb:
        raise ImageValidationError(
            f"File size ({size_mb:.1f} MB) exceeds the {max_size_mb} MB limit."
        )

    # Attempt to open with Pillow to confirm it is a valid image
    import io

    try:
        img = Image.open(io.BytesIO(file_bytes))
        img.verify()  # checks integrity
        # Re-open after verify (verify can leave the file unusable)
        img = Image.open(io.BytesIO(file_bytes))
        width, height = img.size
        fmt = img.format or "UNKNOWN"
    except Exception as exc:
        raise ImageValidationError(
            f"The file could not be read as a valid image: {exc}"
        ) from exc

    return {
        "width": width,
        "height": height,
        "format": fmt,
        "file_size": len(file_bytes),
        "filename": filename,
    }


def assess_image_quality(
    file_bytes: bytes,
) -> dict[str, Any]:
    """Run basic quality heuristics on an image.

    Returns a dict with:
      - ``quality_score``: float 0-1 (higher is better).
      - ``warnings``: list of human-readable warning strings.

    This is a *prototype* heuristic, not a validated clinical quality check.
    """
    import io

    warnings: list[str] = []
    score = 1.0

    img = Image.open(io.BytesIO(file_bytes))
    width, height = img.size

    # Very small image
    if width < 100 or height < 100:
        warnings.append("Image resolution is very low (< 100 px on one side).")
        score -= 0.4
    elif width < 224 or height < 224:
        warnings.append("Image is smaller than the model input size (224×224).")
        score -= 0.2

    # Very large (may slow processing)
    if width > 4000 or height > 4000:
        warnings.append("Image is very large and will be down-scaled for analysis.")

    # Grayscale check
    if img.mode in ("L", "1"):
        warnings.append("Image appears to be grayscale; colour may improve accuracy.")
        score -= 0.1

    score = max(0.0, min(1.0, score))

    return {"quality_score": round(score, 2), "warnings": warnings}


# ── Text / form validation ────────────────────────────────────────────────

def validate_patient_name(name: str) -> str:
    """Return a cleaned patient name or raise ValueError."""
    name = name.strip()
    if not name:
        raise ValueError("Patient name must not be empty.")
    if len(name) > 200:
        raise ValueError("Patient name must be 200 characters or fewer.")
    return name


def validate_age(age: int | str) -> int:
    """Return a valid integer age or raise ValueError."""
    age_int = int(age)
    if age_int < 0 or age_int > 150:
        raise ValueError("Age must be between 0 and 150.")
    return age_int


_PATIENT_ID_RE = re.compile(r"^DF-\d{6}$")


def validate_patient_id(patient_id: str) -> str:
    """Check that a patient ID matches the expected DF-NNNNNN format."""
    if not _PATIENT_ID_RE.match(patient_id):
        raise ValueError(
            f"Patient ID '{patient_id}' does not match the expected format DF-NNNNNN."
        )
    return patient_id


def validate_severity(value: int | str, field_name: str = "severity") -> int:
    """Validate a 0–10 severity / pain scale value."""
    val = int(value)
    if val < 0 or val > 10:
        raise ValueError(f"{field_name} must be between 0 and 10.")
    return val
