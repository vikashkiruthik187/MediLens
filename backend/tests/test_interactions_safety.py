"""Safety and evidence-only interaction checker tests."""

from fastapi.testclient import TestClient

from app.core.safety import DISCLAIMER_TEXT, NOT_FOUND_INTERACTION_MSG, strip_dosing_instructions


def _id_for(client: TestClient, name: str) -> int:
    resp = client.get("/api/drugs/search", params={"q": name}).json()
    return resp["results"][0]["drug"]["id"]


def test_interaction_found_returns_cited_evidence(client: TestClient) -> None:
    warfarin_id = _id_for(client, "Warfarin")
    aspirin_id = _id_for(client, "Aspirin")

    resp = client.post("/api/interactions/check", json={"drug_ids": [warfarin_id, aspirin_id]})
    assert resp.status_code == 200
    data = resp.json()
    assert data["disclaimer"] == DISCLAIMER_TEXT
    pair = data["pairs"][0]
    assert pair["found"] is True
    assert pair["evidence"]
    assert pair["evidence"][0]["source_name"]
    assert pair["evidence"][0]["source_url"]


def test_interaction_not_found_uses_exact_safety_wording(client: TestClient) -> None:
    cetirizine_id = _id_for(client, "Cetirizine")
    montelukast_id = _id_for(client, "Montelukast")

    resp = client.post("/api/interactions/check", json={"drug_ids": [cetirizine_id, montelukast_id]})
    assert resp.status_code == 200
    pair = resp.json()["pairs"][0]
    assert pair["found"] is False
    assert pair["message"] == NOT_FOUND_INTERACTION_MSG
    assert "does not mean the combination is safe" in pair["message"]


def test_strip_dosing_instructions_removes_dosage_advice() -> None:
    raw = "Take 2 tablets daily for pain. Monitor liver function."
    cleaned = strip_dosing_instructions(raw)
    assert "Take 2 tablets" not in cleaned
    assert "Monitor liver function." in cleaned


def test_twenty_hand_verified_pairs_behave_correctly(client: TestClient) -> None:
    expected_found = [
        ("Warfarin", "Ibuprofen"),
        ("Warfarin", "Aspirin"),
        ("Warfarin", "Clopidogrel"),
        ("Warfarin", "Omeprazole"),
        ("Warfarin", "Ciprofloxacin"),
        ("Warfarin", "Fluoxetine"),
        ("Warfarin", "Acetaminophen"),
        ("Omeprazole", "Clopidogrel"),
        ("Lisinopril", "Ibuprofen"),
        ("Lisinopril", "Losartan"),
        ("Simvastatin", "Amlodipine"),
        ("Aspirin", "Ibuprofen"),
        ("Aspirin", "Fluoxetine"),
        ("Aspirin", "Clopidogrel"),
        ("Prednisone", "Metformin"),
        ("Prednisone", "Ibuprofen"),
        ("Furosemide", "Lisinopril"),
        ("Furosemide", "Ibuprofen"),
    ]
    expected_not_found = [
        ("Cetirizine", "Montelukast"),
        ("Cetirizine", "Levothyroxine"),
    ]

    for a, b in expected_found:
        resp = client.post(
            "/api/interactions/check",
            json={"drug_ids": [_id_for(client, a), _id_for(client, b)]},
        )
        assert resp.status_code == 200
        assert resp.json()["pairs"][0]["found"] is True, f"Expected evidence for {a} + {b}"

    for a, b in expected_not_found:
        resp = client.post(
            "/api/interactions/check",
            json={"drug_ids": [_id_for(client, a), _id_for(client, b)]},
        )
        assert resp.status_code == 200
        pair = resp.json()["pairs"][0]
        assert pair["found"] is False
        assert pair["message"] == NOT_FOUND_INTERACTION_MSG
