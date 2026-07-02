from __future__ import annotations


def test_schedule_conflict_detection(client, auth_headers):
    first = client.post(
        "/api/v1/schedules/items",
        headers=auth_headers,
        json={
            "type": "study",
            "title": "Math Practice",
            "start_time": "2026-06-14T10:00:00Z",
            "end_time": "2026-06-14T10:45:00Z",
            "reminder_minutes": 15,
        },
    )
    assert first.status_code == 200

    overlap = client.post(
        "/api/v1/schedules/conflicts/check",
        headers=auth_headers,
        json={"start_time": "2026-06-14T10:30:00Z", "end_time": "2026-06-14T11:00:00Z"},
    )
    assert overlap.json()["data"]["has_conflict"] is True

    free = client.post(
        "/api/v1/schedules/conflicts/check",
        headers=auth_headers,
        json={"start_time": "2026-06-14T12:00:00Z", "end_time": "2026-06-14T12:30:00Z"},
    )
    assert free.json()["data"]["has_conflict"] is False
