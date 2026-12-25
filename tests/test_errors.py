from __future__ import annotations

import pytest


@pytest.mark.parametrize(
    ("path", "created", "fields"),
    [
        ("/hosts", {"hostname": "example.com"}, ["hostname", "port", "active"]),
        ("/notification-emails", {"email": "ops@example.com"}, ["email", "active"]),
        ("/notification-telegram-chats", {"chat_id": "123"}, ["chat_id", "active"]),
    ],
)
def test_updates_reject_null_except_in_description(client, auth_headers, path, created, fields):
    original = client.post(path, json={**created, "description": "text"}, headers=auth_headers).json()
    url = f"{path}/{original['id']}"
    for field in fields:
        response = client.put(url, json={field: None}, headers=auth_headers)
        assert response.status_code == 422
        assert response.json()["error"] == "validation_error"
        assert response.json()["details"][0]["loc"] == ["body", field]
    assert client.get(url, headers=auth_headers).json() == original
    assert client.put(url, json={"description": None}, headers=auth_headers).json()["description"] is None


def test_non_ascii_token_is_unauthorized(client):
    response = client.get("/hosts", headers={"Authorization": "Bearer tést".encode()})
    assert response.status_code == 401
    assert response.json()["error"] == "unauthorized"


def test_non_ascii_token_can_be_configured(client, monkeypatch):
    from app.config.settings import get_settings
    monkeypatch.setenv("API_BEARER_TOKEN", "contraseña")
    get_settings.cache_clear()
    assert client.get("/hosts", headers={"Authorization": "Bearer contraseña".encode()}).status_code == 200


@pytest.mark.parametrize("path", ["/hosts/{}", "/notification-emails/{}", "/notification-telegram-chats/{}"])
def test_out_of_range_ids_are_rejected(client, auth_headers, path):
    assert client.get(path.format(2**63), headers=auth_headers).status_code == 422
    assert client.get(path.format(2**63 - 1), headers=auth_headers).status_code == 404


@pytest.mark.parametrize("body", ['{"hostname": "example.com", "port": NaN}', '{"port": Infinity}', '{"hostname": "\\ud800"}'])
def test_values_that_json_cannot_represent_are_rejected(client, auth_headers, body):
    response = client.post("/hosts", content=body, headers={**auth_headers, "Content-Type": "application/json"})
    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"


def test_router_errors_use_the_common_format(client):
    missing = client.get("/missing")
    assert missing.status_code == 404
    assert missing.json() == {"error": "http_error", "message": "Not Found"}
    not_allowed = client.post("/health")
    assert not_allowed.status_code == 405
    assert not_allowed.json() == {"error": "http_error", "message": "Method Not Allowed"}
    assert not_allowed.headers["allow"] == "GET"
