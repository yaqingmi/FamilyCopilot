from __future__ import annotations


def _register(client, username="alice", email="alice@example.com", password="secret123"):
    return client.post(
        "/api/v1/auth/register",
        json={"username": username, "email": email, "password": password},
    )


def test_health(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["data"]["status"] == "ok"


def test_register_returns_dev_code_and_unverified(client):
    resp = _register(client)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["email_verified"] is False
    assert len(data["dev_code"]) == 6


def test_register_rejects_chinese_username(client):
    resp = _register(client, username="小明", email="cn@example.com")
    assert resp.status_code == 422


def test_login_requires_verification(client):
    _register(client, username="bob", email="bob@example.com")
    resp = client.post("/api/v1/auth/login", json={"username": "bob", "password": "secret123"})
    assert resp.status_code == 403
    assert resp.json()["code"] == "EMAIL_NOT_VERIFIED"


def test_full_register_verify_login(client):
    reg = _register(client, username="carol", email="carol@example.com")
    code = reg.json()["data"]["dev_code"]

    verify = client.post("/api/v1/auth/verify-email", json={"email": "carol@example.com", "code": code})
    assert verify.status_code == 200

    login = client.post("/api/v1/auth/login", json={"username": "carol", "password": "secret123"})
    assert login.status_code == 200
    assert login.json()["data"]["access_token"]


def test_login_with_email(client):
    reg = _register(client, username="kyle", email="kyle@example.com")
    code = reg.json()["data"]["dev_code"]
    client.post("/api/v1/auth/verify-email", json={"email": "kyle@example.com", "code": code})

    # 用邮箱代替用户名登录
    login = client.post("/api/v1/auth/login", json={"username": "kyle@example.com", "password": "secret123"})
    assert login.status_code == 200
    assert login.json()["data"]["access_token"]


def test_wrong_password_rejected(client):
    reg = _register(client, username="dave", email="dave@example.com")
    code = reg.json()["data"]["dev_code"]
    client.post("/api/v1/auth/verify-email", json={"email": "dave@example.com", "code": code})

    resp = client.post("/api/v1/auth/login", json={"username": "dave", "password": "wrongpass"})
    assert resp.status_code == 401


def test_duplicate_username_and_email(client):
    reg = _register(client, username="erin", email="erin@example.com")
    code = reg.json()["data"]["dev_code"]
    client.post("/api/v1/auth/verify-email", json={"email": "erin@example.com", "code": code})

    dup_user = _register(client, username="erin", email="other@example.com")
    assert dup_user.status_code == 409
    dup_email = _register(client, username="erin2", email="erin@example.com")
    assert dup_email.status_code == 409


def test_reregister_unverified_email_allowed(client):
    # 第一次注册但不验证（模拟没收到验证码）
    first = _register(client, username="ivan", email="ivan@example.com")
    assert first.status_code == 200

    # 同邮箱换个用户名重新注册：应允许（覆盖未验证账户）
    again = _register(client, username="ivan_new", email="ivan@example.com", password="newpass123")
    assert again.status_code == 200
    code = again.json()["data"]["dev_code"]

    # 用新用户名+新密码验证并登录成功
    client.post("/api/v1/auth/verify-email", json={"email": "ivan@example.com", "code": code})
    login = client.post("/api/v1/auth/login", json={"username": "ivan_new", "password": "newpass123"})
    assert login.status_code == 200


def test_verify_wrong_code(client):
    _register(client, username="frank", email="frank@example.com")
    resp = client.post("/api/v1/auth/verify-email", json={"email": "frank@example.com", "code": "000000"})
    assert resp.status_code == 422


def test_forgot_and_reset_password(client):
    reg = _register(client, username="grace", email="grace@example.com")
    code = reg.json()["data"]["dev_code"]
    client.post("/api/v1/auth/verify-email", json={"email": "grace@example.com", "code": code})

    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "grace@example.com"})
    assert forgot.status_code == 200
    reset_code = forgot.json()["data"]["dev_code"]

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"email": "grace@example.com", "code": reset_code, "new_password": "newsecret1"},
    )
    assert reset.status_code == 200

    old = client.post("/api/v1/auth/login", json={"username": "grace", "password": "secret123"})
    assert old.status_code == 401
    new = client.post("/api/v1/auth/login", json={"username": "grace", "password": "newsecret1"})
    assert new.status_code == 200


def test_me_requires_auth(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401
    assert resp.json()["code"] == "UNAUTHORIZED"


def test_me_with_auth(client, auth_headers):
    resp = client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["data"]["username"] == "tom_student"


def test_refresh_rotates_token(client):
    reg = _register(client, username="henry", email="henry@example.com")
    code = reg.json()["data"]["dev_code"]
    client.post("/api/v1/auth/verify-email", json={"email": "henry@example.com", "code": code})
    login = client.post("/api/v1/auth/login", json={"username": "henry", "password": "secret123"}).json()["data"]

    old_refresh = login["refresh_token"]
    resp = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert resp.status_code == 200
    new_refresh = resp.json()["data"]["refresh_token"]
    assert new_refresh != old_refresh

    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert reuse.status_code == 401


def test_logout_revokes_refresh(client):
    reg = _register(client, username="logouter", email="l@example.com")
    code = reg.json()["data"]["dev_code"]
    client.post("/api/v1/auth/verify-email", json={"email": "l@example.com", "code": code})
    login = client.post("/api/v1/auth/login", json={"username": "logouter", "password": "secret123"}).json()["data"]
    headers = {"Authorization": f"Bearer {login['access_token']}"}

    resp = client.post("/api/v1/auth/logout", json={"refresh_token": login["refresh_token"]}, headers=headers)
    assert resp.status_code == 200

    reuse = client.post("/api/v1/auth/refresh", json={"refresh_token": login["refresh_token"]})
    assert reuse.status_code == 401
