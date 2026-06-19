def generate_event(is_duplicate=False, previous_events=None):
    if is_duplicate and previous_events:
        return random.choice(previous_events)

    event = {
        "topic": "user_action",
        "event_id": "TEST-123",
        "timestamp": "2025-01-01T00:00:00Z",
        "source": "publisher-simulator",
        "payload": {
            "action_code": 100,
            "description": "Simulated log data"
        }
    }

    return event