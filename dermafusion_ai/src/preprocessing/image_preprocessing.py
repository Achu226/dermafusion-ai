"""
Image preprocessing pipeline for DermaFusion AI.

Handles image loading, validation, quality assessment, model preprocessing,
and secure file storage for skin disease images.
"""

import io
import hashlib
import logging
import uuid
from pathlib import Path
from typing import Any, Optional, Union

import numpy as np
from PIL import Image, ImageFilter, ImageStat

logger = logging.getLogger(__name__)

# Lazy torch imports to avoid startup cost when not needed
_torch = None
_transforms = None


def _import_torch():
    global _torch, _transforms
    if _torch is None:
        try:
            import torch
            import torchvision.transforms as T
            _torch = torch
            _transforms = T
        except ImportError:
            raise ImportError(
                "PyTorch and torchvision are required for model preprocessing. "
                "Install with: pip install torch torchvision"
            )
    return _torch, _transforms


# ImageNet normalization constants
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png"}
MAX_IMAGE_DIMENSION = 10000  # pixels


def load_image(path_or_bytes: Union[str, Path, bytes, io.BytesIO]) -> Image.Image:
    """Load an image from a file path or bytes.

    Args:
        path_or_bytes: File path, raw bytes, or BytesIO object.

    Returns:
        PIL Image in RGB mode.

    Raises:
        ValueError: If the image cannot be loaded or decoded.
    """
    try:
        if isinstance(path_or_bytes, (str, Path)):
            img = Image.open(path_or_bytes)
        elif isinstance(path_or_bytes, bytes):
            img = Image.open(io.BytesIO(path_or_bytes))
        elif isinstance(path_or_bytes, io.BytesIO):
            path_or_bytes.seek(0)
            img = Image.open(path_or_bytes)
        else:
            raise ValueError(f"Unsupported input type: {type(path_or_bytes)}")

        # Convert to RGB (handles RGBA, grayscale, palette images)
        if img.mode != "RGB":
            img = img.convert("RGB")

        return img
    except (OSError, SyntaxError) as exc:
        raise ValueError(f"Cannot load or decode image: {exc}") from exc


def validate_image(
    image: Union[Image.Image, Any],
    max_size_mb: float = 10.0,
    file_size_bytes: Optional[int] = None,
) -> tuple[bool, str]:
    """Validate an image for processing.

    Args:
        image: PIL Image to validate.
        max_size_mb: Maximum file size in megabytes.
        file_size_bytes: Actual file size in bytes, if known.

    Returns:
        Tuple of (is_valid, message).
    """
    if not isinstance(image, Image.Image):
        return False, "Input is not a valid image."

    width, height = image.size

    if width < 10 or height < 10:
        return False, f"Image too small: {width}×{height}px. Minimum is 10×10."

    if width > MAX_IMAGE_DIMENSION or height > MAX_IMAGE_DIMENSION:
        return False, (
            f"Image too large: {width}×{height}px. "
            f"Maximum dimension is {MAX_IMAGE_DIMENSION}px."
        )

    if file_size_bytes is not None:
        size_mb = file_size_bytes / (1024 * 1024)
        if size_mb > max_size_mb:
            return False, f"File size ({size_mb:.1f} MB) exceeds limit ({max_size_mb} MB)."

    # Estimate in-memory size if file size unknown
    if file_size_bytes is None:
        buf = io.BytesIO()
        image.save(buf, format="PNG")
        est_size = buf.tell()
        if est_size > max_size_mb * 1024 * 1024 * 3:  # generous for uncompressed
            return False, "Image data appears unusually large."

    return True, "Image is valid."


def assess_quality(image: Image.Image) -> dict:
    """Assess the quality of a skin image.

    Checks for potential issues: too small for meaningful analysis, possibly
    blurred, too dark or too bright.

    Args:
        image: PIL Image to assess.

    Returns:
        Dictionary with 'score' (0-100), 'warnings' list, and 'details' dict.
    """
    warnings: list[str] = []
    details: dict[str, Any] = {}
    score = 100.0

    width, height = image.size
    details["dimensions"] = f"{width}×{height}"

    # --- Resolution check ---
    if width < 100 or height < 100:
        warnings.append(
            f"Very low resolution ({width}×{height}). "
            "Images below 100×100 may yield unreliable results."
        )
        score -= 30
    elif width < 224 or height < 224:
        warnings.append(
            f"Low resolution ({width}×{height}). "
            "Model input is 224×224; upscaling may reduce quality."
        )
        score -= 15

    # --- Blur detection via Laplacian variance ---
    try:
        gray = image.convert("L")
        gray_array = np.array(gray, dtype=np.float64)
        # Approximate Laplacian via convolution
        laplacian = (
            gray_array[:-2, 1:-1]
            + gray_array[2:, 1:-1]
            + gray_array[1:-1, :-2]
            + gray_array[1:-1, 2:]
            - 4 * gray_array[1:-1, 1:-1]
        )
        lap_var = float(np.var(laplacian))
        details["laplacian_variance"] = round(lap_var, 2)

        if lap_var < 50:
            warnings.append(
                "Image may be blurred (low Laplacian variance). "
                "Try re-capturing with a steady hand and good focus."
            )
            score -= 20
        elif lap_var < 100:
            warnings.append("Image sharpness is moderate; a clearer image is preferred.")
            score -= 10
    except Exception:
        details["laplacian_variance"] = None

    # --- Brightness check ---
    try:
        stat = ImageStat.Stat(image)
        mean_brightness = sum(stat.mean[:3]) / 3.0
        details["mean_brightness"] = round(mean_brightness, 1)

        if mean_brightness < 40:
            warnings.append(
                "Image appears very dark. Ensure adequate lighting when capturing."
            )
            score -= 20
        elif mean_brightness < 70:
            warnings.append("Image appears somewhat dark.")
            score -= 10
        elif mean_brightness > 230:
            warnings.append(
                "Image appears overexposed / very bright. "
                "Avoid direct flash on skin."
            )
            score -= 20
        elif mean_brightness > 200:
            warnings.append("Image brightness is high; slight overexposure possible.")
            score -= 10
    except Exception:
        details["mean_brightness"] = None

    # --- Saturation check ---
    try:
        hsv = image.convert("HSV")
        s_channel = np.array(hsv)[:, :, 1]
        mean_sat = float(np.mean(s_channel))
        details["mean_saturation"] = round(mean_sat, 1)

        if mean_sat < 15:
            warnings.append(
                "Very low colour saturation. Image may be washed out or grayscale."
            )
            score -= 10
    except Exception:
        details["mean_saturation"] = None

    score = max(0.0, min(100.0, score))

    return {
        "score": round(score),
        "warnings": warnings,
        "details": details,
        "quality_level": (
            "good" if score >= 70 else "acceptable" if score >= 50 else "poor"
        ),
    }


def preprocess_for_model(
    image: Image.Image,
    target_size: tuple[int, int] = (224, 224),
) -> "torch.Tensor":
    """Preprocess a PIL Image for model inference.

    Resizes, converts to tensor, and applies ImageNet normalisation.

    Args:
        image: PIL Image in RGB mode.
        target_size: (height, width) for the model input.

    Returns:
        A float32 tensor of shape (1, 3, H, W).
    """
    torch, T = _import_torch()

    transform = T.Compose([
        T.Resize(target_size),
        T.CenterCrop(target_size),
        T.ToTensor(),
        T.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ])

    if image.mode != "RGB":
        image = image.convert("RGB")

    tensor = transform(image)  # (3, H, W)
    return tensor.unsqueeze(0)  # (1, 3, H, W)


def preprocess_batch(
    images: list[Image.Image],
    target_size: tuple[int, int] = (224, 224),
) -> "torch.Tensor":
    """Preprocess a list of PIL Images into a batched tensor.

    Args:
        images: List of PIL Images.
        target_size: (height, width) for the model input.

    Returns:
        A float32 tensor of shape (N, 3, H, W).
    """
    torch, _ = _import_torch()

    tensors = [preprocess_for_model(img, target_size).squeeze(0) for img in images]
    return torch.stack(tensors)


def resize_and_normalize(
    image: Image.Image,
    target_size: tuple[int, int] = (224, 224),
) -> Image.Image:
    """Resize and normalise an image for display (not model input).

    Maintains aspect ratio by fitting within target_size and pasting on a
    white background.
    """
    img = image.copy()
    img.thumbnail(target_size, Image.LANCZOS)
    return img


def save_uploaded_image(
    uploaded_file,
    patient_id: str,
    visit_id: int,
    storage_dir: Union[str, Path],
) -> tuple[str, dict]:
    """Save an uploaded image securely.

    Generates a safe filename and stores the image under
    ``storage_dir/<patient_id>/<visit_id>/<uuid>.<ext>``.

    Args:
        uploaded_file: A Streamlit UploadedFile or file-like object with
            ``name``, ``read()``, and ``size`` attributes.
        patient_id: The patient's identifier.
        visit_id: The associated visit ID.
        storage_dir: Root storage directory.

    Returns:
        Tuple of (relative_path, metadata_dict).

    Raises:
        ValueError: On invalid file type or content.
    """
    storage_dir = Path(storage_dir)

    # Validate extension
    original_name = getattr(uploaded_file, "name", "upload.jpg")
    ext = Path(original_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{ext}'. Allowed: {ALLOWED_EXTENSIONS}"
        )

    # Read bytes
    raw = uploaded_file.read() if hasattr(uploaded_file, "read") else uploaded_file
    if isinstance(raw, memoryview):
        raw = bytes(raw)

    # Verify it is a valid image
    try:
        img = Image.open(io.BytesIO(raw))
        img.verify()
    except Exception as exc:
        raise ValueError(f"File does not contain a valid image: {exc}") from exc

    # Reload after verify (verify may leave image in unusable state)
    img = Image.open(io.BytesIO(raw))
    width, height = img.size

    # Build safe path
    safe_id = "".join(c for c in patient_id if c.isalnum() or c in "-_")
    unique = uuid.uuid4().hex[:12]
    safe_name = f"{unique}{ext}"

    dest_dir = storage_dir / safe_id / str(visit_id)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / safe_name

    dest_path.write_bytes(raw)

    file_hash = hashlib.sha256(raw).hexdigest()

    relative_path = f"{safe_id}/{visit_id}/{safe_name}"

    metadata = {
        "original_filename": original_name,
        "filename": safe_name,
        "file_path": relative_path,
        "file_size": len(raw),
        "mime_type": f"image/{ext.lstrip('.')}",
        "width": width,
        "height": height,
        "sha256": file_hash,
    }

    logger.info(
        "Saved image %s for patient %s visit %d (%d bytes)",
        safe_name, patient_id, visit_id, len(raw),
    )

    return relative_path, metadata
