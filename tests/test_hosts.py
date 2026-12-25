from __future__ import annotations

import pytest

from tests.test_certificate_status import FakeChecker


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


@pytest.mark.parametrize(("change", "cleared"), [({"hostname": "other.com"}, True), ({"port": 8443}, True), ({"hostname": "Example.com", "port": 443, "description": "New", "active": False}, False)])
def test_changing_the_address_clears_the_certificate_state(client, auth_headers, change, cleared):
    from app.api.dependencies import get_certificate_checker
    state = ("last_checked_at", "certificate_issued_at", "certificate_expires_at", "certificate_days_remaining", "status")
    client.app.dependency_overrides[get_certificate_checker] = lambda: FakeChecker()
    host_id = client.post("/hosts", json={"hostname": "example.com"}, headers=auth_headers).json()["id"]
    checked = client.post(f"/checks/hosts/{host_id}/run?notify=false", headers=auth_headers).json()
    assert all(checked[field] is not None for field in state)
    updated = client.put(f"/hosts/{host_id}", json=change, headers=auth_headers).json()
    assert [updated[field] for field in state] == [None if cleared else checked[field] for field in state]
