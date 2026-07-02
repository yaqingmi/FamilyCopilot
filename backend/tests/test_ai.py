from __future__ import annotations


def test_ai_conversation_and_message(client, auth_headers):
    conv = client.post(
        "/api/v1/ai/conversations",
        headers=auth_headers,
        json={"title": "Math Homework Help"},
    )
    assert conv.status_code == 200
    conv_id = conv.json()["data"]["conversation_id"]

    msg = client.post(
        f"/api/v1/ai/conversations/{conv_id}/messages",
        headers=auth_headers,
        json={"message": "Help me plan my homework", "context": {"grade": "Grade 4"}},
    )
    assert msg.status_code == 200
    assert msg.json()["data"]["assistant_reply"]

    history = client.get(f"/api/v1/ai/conversations/{conv_id}/messages", headers=auth_headers)
    assert history.json()["data"]["pagination"]["total"] == 1


def test_ai_message_on_missing_conversation(client, auth_headers):
    resp = client.post(
        "/api/v1/ai/conversations/conv_missing/messages",
        headers=auth_headers,
        json={"message": "hi"},
    )
    assert resp.status_code == 404
    assert resp.json()["code"] == "RESOURCE_NOT_FOUND"
