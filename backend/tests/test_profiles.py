from __future__ import annotations


def test_get_profile_default(client, auth_headers):
    resp = client.get("/api/v1/profiles/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["occupation"] == "student"


def test_update_profile_student_fields(client, auth_headers):
    resp = client.put(
        "/api/v1/profiles/me",
        headers=auth_headers,
        json={
            "age": 10,
            "gender": "male",
            "occupation": "student",
            "grade": "Grade 4",
            "school": "Green Lake Primary School",
        },
    )
    assert resp.status_code == 200
    assert resp.json()["data"]["updated"] is True

    fetched = client.get("/api/v1/profiles/me", headers=auth_headers).json()["data"]
    assert fetched["age"] == 10
    assert fetched["grade"] == "Grade 4"
    assert fetched["school"] == "Green Lake Primary School"
