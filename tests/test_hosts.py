from __future__ import annotations

def test_hosts_crud(client, auth_headers):
    created = client.post("/hosts", json={"hostname": "Example.com", "description": "Main site"}, headers=auth_headers)
    assert created.status_code == 201
    host = created.json()
    assert host["hostname"] == "example.com"
    assert host["port"] == 443
    listed = client.get("/hosts", headers=auth_headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    fetched = client.get(f"/hosts/{host['id']}", headers=auth_headers)
    assert fetched.status_code == 200
    updated = client.put(f"/hosts/{host['id']}", json={"port": 8443, "active": False}, headers=auth_headers)
    assert updated.status_code == 200
    assert updated.json()["port"] == 8443
    assert updated.json()["active"] is False
    details = client.get("/hosts/details", headers=auth_headers)
    assert details.status_code == 200
    assert len(details.json()) == 1
    deleted = client.delete(f"/hosts/{host['id']}", headers=auth_headers)
    assert deleted.status_code == 200
    assert client.get(f"/hosts/{host['id']}", headers=auth_headers).status_code == 404


def test_hostname_and_port_validation(client, auth_headers):
    invalid_scheme = client.post("/hosts", json={"hostname": "https://example.com"}, headers=auth_headers)
    assert invalid_scheme.status_code == 422
    invalid_port = client.post("/hosts", json={"hostname": "example.com", "port": 70000}, headers=auth_headers)
    assert invalid_port.status_code == 422


def test_duplicate_hosts_are_rejected(client, auth_headers):
    first = client.post("/hosts", json={"hostname": "example.com", "port": 443}, headers=auth_headers)
    assert first.status_code == 201
    second = client.post("/hosts", json={"hostname": "example.com", "port": 443}, headers=auth_headers)
    assert second.status_code == 409
    assert second.json()["error"] == "host_already_exists"
