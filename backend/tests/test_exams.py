from __future__ import annotations


def test_exam_flow_and_trends(client, auth_headers):
    create = client.post(
        "/api/v1/exams",
        headers=auth_headers,
        json={
            "subject": "English",
            "exam_date": "2026-07-01T01:00:00Z",
            "scope": "Unit 1-4",
            "target_score": 95,
        },
    )
    assert create.status_code == 200
    exam_id = create.json()["data"]["exam_id"]

    result = client.post(
        f"/api/v1/exams/{exam_id}/result",
        headers=auth_headers,
        json={"actual_score": 93, "notes": "More vocabulary review"},
    )
    assert result.json()["data"]["actual_score"] == 93

    trends = client.get("/api/v1/exams/trends?subject=English", headers=auth_headers)
    assert trends.status_code == 200
    body = trends.json()["data"]
    assert body["count"] == 1
    assert body["average_score"] == 93
