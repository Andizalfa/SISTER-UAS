from fastapi.testclient import TestClient
import uuid
from main import app

client = TestClient(app)

def get_unique_id():
    return str(uuid.uuid4())

# ID yang dibagikan antar test di file ini
shared_event_id = get_unique_id()

def test_5_dedup_first_time_process():
    response = client.post("/publish", json={
        "topic": "test_dedup",
        "event_id": shared_event_id,
        "timestamp": "2026-06-18T10:00:00Z",
        "source": "pytest",
        "payload": {"status": "first"}
    })
    assert response.json()["status"] == "processed"

def test_6_dedup_duplicate_is_ignored():
    response = client.post("/publish", json={
        "topic": "test_dedup",
        "event_id": shared_event_id,
        "timestamp": "2026-06-18T10:00:00Z",
        "source": "pytest",
        "payload": {"status": "first"}
    })
    assert response.json()["status"] == "ignored"
    assert response.json()["detail"] == "duplicate event"

def test_7_dedup_same_id_different_topic():
    response = client.post("/publish", json={
        "topic": "test_dedup_other_topic",
        "event_id": shared_event_id, 
        "timestamp": "2026-06-18T10:00:00Z",
        "source": "pytest",
        "payload": {}
    })
    assert response.json()["status"] == "processed"

def test_8_dedup_same_topic_different_id():
    response = client.post("/publish", json={
        "topic": "test_dedup",
        "event_id": get_unique_id(),
        "timestamp": "2026-06-18T10:00:00Z",
        "source": "pytest",
        "payload": {}
    })
    assert response.json()["status"] == "processed"

def test_9_publish_empty_payload():
    response = client.post("/publish", json={
        "topic": "test_payload",
        "event_id": get_unique_id(),
        "timestamp": "2026-06-18T10:00:00Z",
        "source": "pytest",
        "payload": {}
    })
    assert response.json()["status"] == "processed"

def test_10_publish_large_payload():
    response = client.post("/publish", json={
        "topic": "test_payload",
        "event_id": get_unique_id(),
        "timestamp": "2026-06-18T10:00:00Z",
        "source": "pytest",
        "payload": {"data": "x" * 10000} 
    })
    assert response.json()["status"] == "processed"