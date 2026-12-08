"""In-memory OpenCV preprocessing + Tesseract / RapidOCR fallback (never writes images to disk)."""

from functools import lru_cache
from pathlib import Path
import shutil

import cv2
import numpy as np
import pytesseract


class OCREngineError(RuntimeError):
    """Raised when OCR cannot be executed cleanly."""


def _find_tesseract_cmd() -> str | None:
    """Locate tesseract binary on PATH or common Windows install paths."""
    found = shutil.which("tesseract")
    if found:
        return found
    for candidate in (
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
    ):
        if candidate.is_file():
            return str(candidate)
    return None


@lru_cache(maxsize=1)
def _get_rapid_ocr():
    """Lazily initialize RapidOCR ONNX runtime engine."""
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR()


def decode_and_upscale(raw_bytes: bytes) -> np.ndarray:
    """Decode an uploaded image in memory and upscale small labels."""
    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise OCREngineError(
            "Could not decode image file. Please upload a valid JPEG, PNG, or WebP."
        )

    height, width = img.shape[:2]
    if max(height, width) < 900:
        scale = 900 / max(height, width)
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    return img


def preprocess_image_bytes(raw_bytes: bytes) -> np.ndarray:
    """Decode and preprocess an uploaded image entirely in memory for Tesseract."""
    img = decode_and_upscale(raw_bytes)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    denoised = cv2.bilateralFilter(gray, 9, 75, 75)
    thresh = cv2.adaptiveThreshold(
        denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
    )
    return thresh


def _extract_with_rapidocr(img: np.ndarray) -> str:
    """Run pure-Python ONNX RapidOCR on an in-memory image."""
    engine = _get_rapid_ocr()
    result, _ = engine(img)
    if not result:
        return ""
    lines = [entry[1] for entry in result if len(entry) >= 2 and entry[1]]
    return " ".join(lines).strip()


def extract_text_from_image(raw_bytes: bytes) -> str:
    """Run OCR on an in-memory image using Tesseract, falling back to RapidOCR."""
    img = decode_and_upscale(raw_bytes)
    tesseract_cmd = _find_tesseract_cmd()

    if tesseract_cmd:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        try:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            denoised = cv2.bilateralFilter(gray, 9, 75, 75)
            thresh = cv2.adaptiveThreshold(
                denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 11
            )
            text = pytesseract.image_to_string(thresh, config="--psm 6").strip()
            if text:
                return text
        except pytesseract.TesseractNotFoundError:
            pass
        except Exception:
            pass

    try:
        return _extract_with_rapidocr(img)
    except Exception as exc:
        raise OCREngineError("Failed to read text from image.") from exc
