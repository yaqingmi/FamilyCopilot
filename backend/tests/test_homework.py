from __future__ import annotations


def test_homework_crud_flow(client, auth_headers):
    create = client.post(
        "/api/v1/homework/tasks",
        headers=auth_headers,
        json={
            "title": "Math Worksheet 5",
            "subject": "Math",
            "due_date": "2026-06-15T12:00:00Z",
            "priority": "high",
            "status": "not_started",
        },
    )
    assert create.status_code == 200
    task_id = create.json()["data"]["task_id"]

    listed = client.get("/api/v1/homework/tasks?subject=Math", headers=auth_headers)
    assert listed.status_code == 200
    assert listed.json()["data"]["pagination"]["total"] == 1

    patched = client.patch(
        f"/api/v1/homework/tasks/{task_id}/status",
        headers=auth_headers,
        json={"status": "completed"},
    )
    assert patched.json()["data"]["status"] == "completed"

    deleted = client.delete(f"/api/v1/homework/tasks/{task_id}", headers=auth_headers)
    assert deleted.json()["data"]["deleted"] is True

    missing = client.get(f"/api/v1/homework/tasks/{task_id}", headers=auth_headers)
    assert missing.status_code == 404
    assert missing.json()["code"] == "RESOURCE_NOT_FOUND"


def test_homework_requires_auth(client):
    resp = client.get("/api/v1/homework/tasks")
    assert resp.status_code == 401
