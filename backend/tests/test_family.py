from __future__ import annotations


def test_student_cannot_create_family_link(client, auth_headers):
    # Default exchanged user has role "student" and lacks guardian permission.
    resp = client.post(
        "/api/v1/family/links",
        headers=auth_headers,
        json={"student_user_id": "usr_other", "permission_level": "full"},
    )
    assert resp.status_code == 403
    assert resp.json()["code"] == "FORBIDDEN"


def test_family_task_and_comment(client, auth_headers):
    task = client.post(
        "/api/v1/family/tasks",
        headers=auth_headers,
        json={
            "title": "Check homework completion",
            "assignee_user_id": "usr_guardian_1",
            "due_date": "2026-06-15T13:00:00Z",
        },
    )
    assert task.status_code == 200
    task_id = task.json()["data"]["task_id"]

    comment = client.post(
        f"/api/v1/family/tasks/{task_id}/comments",
        headers=auth_headers,
        json={"content": "Great progress today!"},
    )
    assert comment.status_code == 200
    assert comment.json()["data"]["content"] == "Great progress today!"
