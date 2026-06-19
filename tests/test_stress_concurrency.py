from fastapi.testclient import TestClient
import concurrent.futures
import time
import uuid
from main import app

client = TestClient(app)

def get_unique_id():
    return str(uuid.uuid4())

# Buat variabel global untuk mencatat ID unik di sesi run ini
shared_race_id = None

def test_16_concurrency_race_condition():
    global shared_race_id
    shared_race_id = get_unique_id() # Catat ID yang dipakai sekarang
    payload = {
        "topic": "test_race_condition",
        "event_id": shared_race_id,
        "timestamp": "2026-06-18T10:00:00Z",
        "source": "pytest",
        "payload": {"test": "concurrency"}
    }
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        futures = [executor.submit(client.post, "/publish", json=payload) for _ in range(10)]
        results = [f.result().json()["status"] for f in futures]
    
    processed_count = results.count("processed")
    ignored_count = results.count("ignored")
    
    assert processed_count == 1, "Race condition terjadi! Event diproses ganda."
    assert ignored_count == 9, "Duplikat gagal diabaikan saat konkurensi."

def test_17_stress_small_batch_execution_time():
    start_time = time.time()
    for _ in range(50):
        client.post("/publish", json={
            "topic": "test_stress",
            "event_id": get_unique_id(),
            "timestamp": "2026-06-18T10:00:00Z",
            "source": "pytest",
            "payload": {}
        })
    end_time = time.time()
    execution_time = end_time - start_time
    assert execution_time < 5.0 

def test_18_stress_batch_duplicates():
    stress_id = get_unique_id()
    data = {
        "topic": "test_stress_dup",
        "event_id": stress_id,
        "timestamp": "2026-06-18T10:00:00Z",
        "source": "pytest",
        "payload": {}
    }
    client.post("/publish", json=data)
    responses = [client.post("/publish", json=data).json()["status"] for _ in range(50)]
    assert all(status == "ignored" for status in responses)

def test_19_persistence_check_via_db():
    global shared_race_id
    response = client.get("/events?topic=test_race_condition")
    data = response.json()
    
    # FILTER KODE: Hanya cari data yang ID-nya sama dengan shared_race_id sesi ini
    current_run_data = [event for event in data if event["event_id"] == shared_race_id]
    
    # Pastikan data sesi ini benar-benar tersimpan tepat 1 kali di DB
    assert len(current_run_data) == 1 

def test_20_integration_service_health():
    stats_resp = client.get("/stats")
    assert stats_resp.status_code == 200
    assert type(stats_resp.json()["uptime"]) == str