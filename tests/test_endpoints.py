from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_11_get_events_success():
    response = client.get("/events?topic=test_dedup")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

def test_12_get_events_respects_limit():
    response = client.get("/events?topic=test_dedup&limit=1")
    assert response.status_code == 200
    assert len(response.json()) <= 1

def test_13_get_events_unknown_topic():
    response = client.get("/events?topic=topic_hantu_123")
    assert response.status_code == 200
    assert response.json() == []

def test_14_get_stats_structure():
    response = client.get("/stats")
    assert response.status_code == 200
    data = response.json()
    assert "received" in data
    assert "unique_processed" in data
    assert "duplicate_dropped" in data

def test_15_stats_events_consistency():
    response = client.get("/stats")
    data = response.json()
    assert data["unique_processed"] + data["duplicate_dropped"] == data["received"]