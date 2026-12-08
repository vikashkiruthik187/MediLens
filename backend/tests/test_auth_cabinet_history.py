"""Tests for JWT auth, bcrypt password hashing, user isolation, and account deletion."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.models import User


def _register(client: TestClient, email: str, password: str = "StrongPass123!") -> dict:
    resp = client.post("/api/auth/register", json={"email": email, "password": password})
    assert resp.status_code == 201
    return resp.json()


def test_passwords_are_hashed_not_plaintext(client: TestClient, db_session: Session) -> None:
    _register(client, "alice@example.com", "MySecretPass99!")
    user = db_session.query(User).filter(User.email == "alice@example.com").first()
    assert user is not None
    assert user.password_hash != "MySecretPass99!"
    assert user.password_hash.startswith("$2")


def test_cabinet_and_history_isolation_between_users(client: TestClient) -> None:
    alice = _register(client, "alice@example.com")
    bob = _register(client, "bob@example.com")

    drug = client.get("/api/drugs/search", params={"q": "metformin"}).json()["results"][0]["drug"]

    add_resp = client.post(
        "/api/cabinet",
        json={"drug_id": drug["id"], "note": "Morning pill"},
        headers={"Authorization": f"Bearer {alice['access_token']}"},
    )
    assert add_resp.status_code == 201
    item_id = add_resp.json()["id"]

    # Bob cannot see or delete Alice's cabinet item
    bob_list = client.get(
        "/api/cabinet", headers={"Authorization": f"Bearer {bob['access_token']}"}
    )
    assert bob_list.status_code == 200
    assert bob_list.json() == []

    bob_del = client.delete(
        f"/api/cabinet/{item_id}",
        headers={"Authorization": f"Bearer {bob['access_token']}"},
    )
    assert bob_del.status_code == 404


def test_delete_account_removes_user(client: TestClient) -> None:
    alice = _register(client, "delete_me@example.com")
    headers = {"Authorization": f"Bearer {alice['access_token']}"}

    del_resp = client.delete("/api/auth/me", headers=headers)
    assert del_resp.status_code == 204

    me_resp = client.get("/api/auth/me", headers=headers)
    assert me_resp.status_code == 401
