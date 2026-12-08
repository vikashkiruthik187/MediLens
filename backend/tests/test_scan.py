"""Tests for image upload validation, OCR mock, voice matching, and confirmation flow."""

import io
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.core.safety import UNIDENTIFIED_MSG


def test_scan_image_rejects_invalid_mime(client: TestClient) -> None:
    resp = client.post(
        "/api/scan/image",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "http_400"


def test_scan_image_rejects_oversized_file(client: TestClient) -> None:
    big = b"\xff\xd8\xff" + (b"0" * (5 * 1024 * 1024 + 10))
    resp = client.post(
        "/api/scan/image",
        files={"file": ("strip.jpg", big, "image/jpeg")},
    )
    assert resp.status_code == 413


def test_scan_image_returns_top_candidates_with_mocked_ocr(client: TestClient) -> None:
    with patch("app.api.routes.scan.extract_text_from_image", return_value="Tylenol 500mg Tablets"):
        resp = client.post(
            "/api/scan/image",
            files={"file": ("box.png", b"\x89PNG\r\n\x1a\n", "image/png")},
        )
    assert resp.status_code == 200
    data = resp.json()
    assert data["identified"] is True
    assert data["candidates"][0]["drug"]["generic_name"] == "Acetaminophen"


def test_scan_voice_low_confidence_returns_unidentified(client: TestClient) -> None:
    resp = client.post("/api/scan/voice", json={"transcript": "zzzzqqqxxx123"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["identified"] is False
    assert data["message"] == UNIDENTIFIED_MSG
    assert data["candidates"] == []


def test_scan_voice_and_confirm_writes_history(client: TestClient) -> None:
    voice_resp = client.post("/api/scan/voice", json={"transcript": "lisinopril"})
    assert voice_resp.status_code == 200
    cand = voice_resp.json()["candidates"][0]

    confirm_resp = client.post(
        "/api/scan/confirm",
        json={
            "input_type": "voice",
            "raw_input": "lisinopril",
            "matched_drug_id": cand["drug"]["id"],
            "confidence": cand["confidence"],
        },
    )
    assert confirm_resp.status_code == 200
    assert confirm_resp.json()["confirmed_drug"]["generic_name"] == "Lisinopril"


def test_scan_image_end_to_end_real_ocr_on_generated_label(client: TestClient) -> None:
    img = Image.new("RGB", (600, 200), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.text((40, 80), "IBUPROFEN 400MG TABLETS", fill=(0, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format="PNG")

    resp = client.post(
        "/api/scan/image",
        files={"file": ("label.png", buf.getvalue(), "image/png")},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["identified"] is True
    assert data["candidates"][0]["drug"]["generic_name"] == "Ibuprofen"
