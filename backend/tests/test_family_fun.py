from __future__ import annotations


def test_rewards_default_members_and_flowers(client, auth_headers):
    listing = client.get("/api/v1/rewards/members", headers=auth_headers)
    assert listing.status_code == 200
    members = listing.json()["data"]["items"]
    assert len(members) == 3  # 默认 爸爸/妈妈/宝贝

    member_id = members[0]["member_id"]
    add = client.patch(f"/api/v1/rewards/members/{member_id}/flowers", headers=auth_headers, json={"delta": 5})
    assert add.json()["data"]["flowers"] == 5

    # 不会低于 0
    sub = client.patch(f"/api/v1/rewards/members/{member_id}/flowers", headers=auth_headers, json={"delta": -100})
    assert sub.json()["data"]["flowers"] == 0


def test_picker_returns_member(client, auth_headers):
    resp = client.get("/api/v1/picker/pick", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["name"]


def test_business_game_buy_and_state(client, auth_headers):
    game = client.get("/api/v1/business/game", headers=auth_headers)
    assert game.status_code == 200
    assert game.json()["data"]["money"] == 100

    # 买不起最贵的会冲突
    expensive = client.post("/api/v1/business/game/buy", headers=auth_headers, json={"shop_id": "space"})
    assert expensive.status_code == 409

    # 柠檬水摊 50 元，买得起
    cheap = client.post("/api/v1/business/game/buy", headers=auth_headers, json={"shop_id": "lemonade"})
    assert cheap.status_code == 200
    data = cheap.json()["data"]
    assert data["money"] == 50
    lemonade = next(s for s in data["shops"] if s["id"] == "lemonade")
    assert lemonade["level"] == 1


def test_business_reset(client, auth_headers):
    client.post("/api/v1/business/game/buy", headers=auth_headers, json={"shop_id": "lemonade"})
    reset = client.post("/api/v1/business/game/reset", headers=auth_headers)
    assert reset.json()["data"]["money"] == 100


def test_outings_default_and_suggest(client, auth_headers):
    listing = client.get("/api/v1/outings", headers=auth_headers)
    assert listing.status_code == 200
    assert len(listing.json()["data"]["items"]) >= 10

    suggest = client.get("/api/v1/outings/suggest", headers=auth_headers)
    assert suggest.status_code == 200
    assert suggest.json()["data"]["idea"]["name"]


def test_outings_add_and_delete(client, auth_headers):
    created = client.post("/api/v1/outings", headers=auth_headers, json={"name": "去爬山", "icon": "⛰️"})
    assert created.status_code == 200
    idea_id = created.json()["data"]["idea_id"]

    deleted = client.delete(f"/api/v1/outings/{idea_id}", headers=auth_headers)
    assert deleted.json()["data"]["deleted"] is True
