import os
import tempfile

os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def test_health():
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}


def test_create_list_delete():
    with TestClient(app) as client:
        created = client.post("/notes", json={"text": "check backups"})
        assert created.status_code == 201
        note_id = created.json()["id"]
        assert any(n["id"] == note_id for n in client.get("/notes").json())
        assert client.delete(f"/notes/{note_id}").status_code == 204
        assert client.delete(f"/notes/{note_id}").status_code == 404


def test_rejects_empty_note():
    with TestClient(app) as client:
        assert client.post("/notes", json={"text": "   "}).status_code == 422


def test_metrics_exposed():
    with TestClient(app) as client:
        client.get("/health")
        body = client.get("/metrics").text
        assert "http_requests_total" in body
