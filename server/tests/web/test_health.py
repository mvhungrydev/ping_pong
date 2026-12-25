from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    print("test_health.py: Sending GET /health")
    response = client.get("/health")
    print(f"test_health.py: Got {response.status_code} {response.json()}")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
