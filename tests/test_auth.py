from __future__ import annotations

def test_public_endpoints_do_not_require_auth(client):
    assert client.get("/health").status_code == 200
    assert client.get("/version").status_code == 200


def test_management_endpoints_require_bearer_token(client):
    response = client.get("/hosts")
    assert response.status_code == 401
    assert response.json()["error"] == "unauthorized"


def test_management_endpoints_accept_bearer_token(client, auth_headers):
    response = client.get("/hosts", headers=auth_headers)
    assert response.status_code == 200
