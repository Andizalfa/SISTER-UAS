from fastapi.testclient import TestClient
import uuid
from main import app

client = TestClient(app)

def get_unique_id():
    return str(uuid.uuid4())

def test_1_schema_valid_event():
    response = client.post("/publish", json={
        "topic": "test_schema",
        "event_id": get_unique_id(),
        "timestamp": "2026-06-18T10:00:00Z",
        "source": "pytest",
        "payload": {"data": "valid"}
    })
    assert response.status_code == 200
    assert response.json()["status"] == "processed"

def test_2_schema_missing_topic():
    response = client.post("/publish", json={
        "event_id": get_unique_id(),
        "timestamp": "2026-06-18T10:00:00Z"
    })
    assert response.status_code == 422 

def test_3_schema_missing_event_id():
    response = client.post("/publish", json={
        "topic": "test_schema",
        "timestamp": "2026-06-18T10:00:00Z"
    })
    assert response.status_code == 422

def test_4_schema_invalid_timestamp():
    response = client.post("/publish", json={
        "topic": "test_schema",
        "event_id": get_unique_id(),
        "timestamp": "bukan-waktu",
        "source": "pytest",
        "payload": {}
    })
    assert response.status_code == 422