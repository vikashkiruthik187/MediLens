"""Tests for drug search, label attribution, and idempotent ingestion."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models import Drug
from scripts.ingest_openfda import seed_demo_data


def test_search_misspelling_finds_drug(client: TestClient) -> None:
    resp = client.get("/api/drugs/search", params={"q": "amoxacilin"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["results"]
    assert data["results"][0]["drug"]["generic_name"] == "Amoxicillin"
    assert "disclaimer" in data


def test_label_always_has_source_and_fetched_at(client: TestClient) -> None:
    search = client.get("/api/drugs/search", params={"q": "warfarin"}).json()
    drug_id = search["results"][0]["drug"]["id"]

    label = client.get(f"/api/drugs/{drug_id}/label")
    assert label.status_code == 200
    body = label.json()
    assert body["sections"]
    for sec in body["sections"]:
        assert sec["source_name"]
        assert sec["source_url"].startswith("https://")
        assert sec["fetched_at"]
    assert "Educational information only" in body["disclaimer"]


def test_ingestion_is_idempotent(db_session: Session) -> None:
    before = db_session.query(Drug).count()
    seed_demo_data(db_session)
    after = db_session.query(Drug).count()
    assert before == after
