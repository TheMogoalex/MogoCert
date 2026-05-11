from __future__ import annotations

def test_notification_email_crud(client, auth_headers):
    created = client.post("/notification-emails", json={"email": "Ops@Example.com", "description": "Ops"}, headers=auth_headers)
    assert created.status_code == 201
    recipient = created.json()
    assert recipient["email"] == "ops@example.com"
    assert client.get("/notification-emails", headers=auth_headers).status_code == 200
    fetched = client.get(f"/notification-emails/{recipient['id']}", headers=auth_headers)
    assert fetched.status_code == 200
    updated = client.put(f"/notification-emails/{recipient['id']}", json={"active": False}, headers=auth_headers)
    assert updated.status_code == 200
    assert updated.json()["active"] is False
    deleted = client.delete(f"/notification-emails/{recipient['id']}", headers=auth_headers)
    assert deleted.status_code == 200


def test_duplicate_notification_emails_are_rejected(client, auth_headers):
    assert client.post("/notification-emails", json={"email": "ops@example.com"}, headers=auth_headers).status_code == 201
    duplicate = client.post("/notification-emails", json={"email": "ops@example.com"}, headers=auth_headers)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"] == "email_already_exists"


def test_telegram_chat_crud(client, auth_headers):
    created = client.post("/notification-telegram-chats", json={"chat_id": "123456", "description": "Ops"}, headers=auth_headers)
    assert created.status_code == 201
    recipient = created.json()
    assert recipient["chat_id"] == "123456"
    assert client.get("/notification-telegram-chats", headers=auth_headers).status_code == 200
    fetched = client.get(f"/notification-telegram-chats/{recipient['id']}", headers=auth_headers)
    assert fetched.status_code == 200
    updated = client.put(f"/notification-telegram-chats/{recipient['id']}", json={"active": False}, headers=auth_headers)
    assert updated.status_code == 200
    assert updated.json()["active"] is False
    deleted = client.delete(f"/notification-telegram-chats/{recipient['id']}", headers=auth_headers)
    assert deleted.status_code == 200


def test_duplicate_telegram_chats_are_rejected(client, auth_headers):
    assert client.post("/notification-telegram-chats", json={"chat_id": "123456"}, headers=auth_headers).status_code == 201
    duplicate = client.post("/notification-telegram-chats", json={"chat_id": "123456"}, headers=auth_headers)
    assert duplicate.status_code == 409
    assert duplicate.json()["error"] == "telegram_chat_already_exists"
