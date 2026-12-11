from pathlib import Path

from fastapi.testclient import TestClient

from app.api import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "customers" in body


def test_migrate_missing_source_is_404():
    response = client.post("/migrate", json={"source": "data/does-not-exist.csv", "reset": True})
    assert response.status_code == 404
    assert response.json()["detail"] == "Source file not found"


def test_migrate_rejects_invalid_field_type():
    response = client.post("/migrate", json={"reset": "yes"})
    assert response.status_code == 422


def test_migrate_runs_sample_file(tmp_path, monkeypatch):
    monkeypatch.setattr("app.api.REPORT_DIR", tmp_path / "reports")
    monkeypatch.setattr("app.api.LOG_PATH", tmp_path / "migration.log")
    database = f"sqlite:///{tmp_path / 'api.db'}"
    response = client.post(
        "/migrate",
        json={"source": "data/source_customers.csv", "database_url": database, "reset": True},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["sign_off"] == "PASS"
    assert body["successful"] == 8
    assert body["failed"] == 6
    assert body["skipped"] == 1
    assert (tmp_path / "reports" / "sign-off.md").is_file()
    assert (tmp_path / "migration.log").is_file()
    assert Path("data/source_customers.csv").is_file()
