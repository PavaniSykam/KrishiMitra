"""Image loading, validation, quality screening, and base64 encoding utilities."""

from __future__ import annotations

import base64
import io
from pathlib import Path
from typing import BinaryIO, Union

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from .config import (
    RETAKE_IMAGE_PROMPT_EN,
    RETAKE_IMAGE_PROMPT_TE,
    Settings,
    get_settings,
)
from .language import LanguageCode
from .schemas import ImageQualityReport

ImageInput = Union[bytes, str, Path, BinaryIO, Image.Image]

SUPPORTED_IMAGE_FORMATS = {"JPEG", "JPG", "PNG", "WEBP"}


def load_image_bytes(image_input: ImageInput) -> tuple[bytes, Image.Image | None, str | None]:
    """Load raw image bytes and open with Pillow if valid.

    Returns ``(raw_bytes, pil_image_or_none, error_message_or_none)``.
    """
    try:
        if isinstance(image_input, Image.Image):
            buf = io.BytesIO()
            fmt = (image_input.format or "PNG").upper()
            if fmt not in SUPPORTED_IMAGE_FORMATS:
                fmt = "PNG"
            image_input.save(buf, format=fmt)
            raw = buf.getvalue()
            return raw, image_input.copy(), None
        if isinstance(image_input, (str, Path)):
            path = Path(image_input)
            if not path.exists():
                return b"", None, f"Image file not found: {path}"
            raw = path.read_bytes()
        elif isinstance(image_input, (bytes, bytearray)):
            raw = bytes(image_input)
        elif hasattr(image_input, "read"):
            raw = image_input.read()
            if isinstance(raw, bytearray):
                raw = bytes(raw)
        else:
            return b"", None, f"Unsupported image input type: {type(image_input).__name__}"

        if not raw:
            return b"", None, "Image data is empty."

        img = Image.open(io.BytesIO(raw))
        img.load()
        original_format = img.format
        img = ImageOps.exif_transpose(img)
        if img.format is None and original_format is not None:
            img.format = original_format
        return raw, img, None
    except UnidentifiedImageError:
        return (
            b"",
            None,
            "Invalid or corrupted image file. Please upload a valid JPEG, PNG, or WebP image.",
        )
    except (OSError, ValueError):
        return (
            b"",
            None,
            "Invalid or corrupted image file. Unable to decode image data.",
        )


def compute_laplacian_variance(gray: np.ndarray) -> float:
    """Compute blur score via discrete 2D Laplacian variance (higher = sharper)."""
    arr = gray.astype(np.float32)
    if arr.shape[0] < 3 or arr.shape[1] < 3:
        return 0.0
    laplacian = (
        arr[:-2, 1:-1]
        + arr[2:, 1:-1]
        + arr[1:-1, :-2]
        + arr[1:-1, 2:]
        - 4.0 * arr[1:-1, 1:-1]
    )
    return float(np.var(laplacian))


def get_retake_prompt(language: LanguageCode = "en") -> str:
    """Return bilingual guidance asking the farmer for a clearer image."""
    return RETAKE_IMAGE_PROMPT_TE if language == "te" else RETAKE_IMAGE_PROMPT_EN


def validate_image_quality(
    image_input: ImageInput,
    *,
    settings: Settings | None = None,
    language: LanguageCode = "en",
) -> tuple[ImageQualityReport, Image.Image | None]:
    """Validate format, file size, resolution, sharpness, brightness, and contrast."""
    cfg = settings or get_settings()
    raw, img, load_err = load_image_bytes(image_input)
    if load_err or img is None:
        return (
            ImageQualityReport(
                is_acceptable=False,
                image_quality="Poor",
                size_bytes=len(raw),
                issues=[load_err or "Could not decode image."],
                retake_prompt=get_retake_prompt(language),
            ),
            None,
        )

    issues: list[str] = []
    size_bytes = len(raw)
    max_bytes = int(cfg.max_image_size_mb * 1024 * 1024)
    fmt = (img.format or "PNG").upper()
    if fmt == "JPG":
        fmt = "JPEG"
    width, height = img.size

    if fmt not in SUPPORTED_IMAGE_FORMATS:
        issues.append(f"Unsupported image format '{fmt}'. Use JPEG, PNG, or WebP.")
    if size_bytes > max_bytes:
        issues.append(
            f"Image file size ({size_bytes / (1024 * 1024):.2f} MB) exceeds limit "
            f"of {cfg.max_image_size_mb:.0f} MB."
        )
    if width < cfg.min_image_width or height < cfg.min_image_height:
        issues.append(
            f"Image resolution ({width}x{height}) is too low "
            f"(minimum {cfg.min_image_width}x{cfg.min_image_height})."
        )

    gray_img = img.convert("L")
    gray = np.asarray(gray_img, dtype=np.float32)
    brightness = float(np.mean(gray))
    contrast = float(np.std(gray))
    # Compute blur on a normalized copy (max edge 512px) for consistent scoring
    eval_img = gray_img.copy()
    eval_img.thumbnail((512, 512))
    blur_score = compute_laplacian_variance(np.asarray(eval_img, dtype=np.float32))

    if brightness < cfg.min_brightness:
        issues.append("Image is too dark / underexposed.")
    elif brightness > cfg.max_brightness:
        issues.append("Image is too bright / overexposed.")

    if contrast < cfg.min_contrast_std:
        issues.append("Image has very low contrast or is mostly blank/uniform.")

    if blur_score < cfg.min_blur_variance:
        issues.append("Image appears blurry or out of focus.")

    is_acceptable = len(issues) == 0
    report = ImageQualityReport(
        is_acceptable=is_acceptable,
        image_quality="Acceptable" if is_acceptable else "Poor",
        width=width,
        height=height,
        format=fmt,
        size_bytes=size_bytes,
        blur_score=round(blur_score, 2),
        brightness=round(brightness, 2),
        contrast=round(contrast, 2),
        issues=issues,
        retake_prompt=None if is_acceptable else get_retake_prompt(language),
    )
    return report, img


def encode_image_to_data_url(img: Image.Image, *, max_dim: int = 1024, quality: int = 85) -> str:
    """Resize if oversized and encode a PIL image as a JPEG base64 data URL."""
    rgb = img.convert("RGB")
    if max(rgb.size) > max_dim:
        rgb.thumbnail((max_dim, max_dim))
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=quality, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{b64}"
