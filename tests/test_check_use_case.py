from __future__ import annotations

from datetime import timedelta

import pytest

from app.application.use_cases import CertificateCheckUseCase
from app.domain.enums import CertificateStatus
from app.domain.exceptions import ResourceNotFoundError
from app.domain.models import CertificateCheckResult
from app.domain.time import utc_now


class ScriptedChecker:
    """Returns the scripted statuses for each hostname, repeating the last one."""

    def __init__(self, statuses, on_check=None):
        self.statuses = {hostname: list(values) for hostname, values in statuses.items()}
        self.on_check = on_check
        self.checked = []

    def check(self, host):
        self.checked.append(host.hostname)
        if self.on_check:
            self.on_check(host)
        values = self.statuses[host.hostname]
        status = values.pop(0) if len(values) > 1 else values[0]
        now = utc_now()
        return CertificateCheckResult(issued_at=now, expires_at=now + timedelta(days=50), days_remaining=50, checked_at=now, status=status)


class SpyNotifications:
    def __init__(self):
        self.notified = []

    def notify_host_issue(self, host):
        self.notified.append((host.hostname, host.status))


@pytest.fixture()
def hosts(client):
    from app.infrastructure.db.database import get_session_factory
    from app.infrastructure.db.repositories import SQLAlchemyHostRepository
    session = get_session_factory()()
    yield SQLAlchemyHostRepository(session)
    session.close()


OK = CertificateStatus.OK
DOWN = CertificateStatus.UNREACHABLE


def test_retry_delays_are_waited_once_for_all_unreachable_hosts(hosts):
    for name in ("a", "b", "c", "d"):
        hosts.create(name, 443, None, True)
    checker = ScriptedChecker({"a": [DOWN], "b": [OK], "c": [DOWN, OK], "d": [DOWN]})
    spy = SpyNotifications()
    waits = []
    summary = CertificateCheckUseCase(hosts, checker, spy, [300, 600], sleep=waits.append).run_all_active()
    assert waits == [300, 600]
    assert checker.checked == ["a", "b", "c", "d", "a", "c", "d", "a", "d"]
    assert (summary.total, summary.ok, summary.unreachable) == (4, 2, 2)
    assert spy.notified == [("a", DOWN), ("d", DOWN)]


def test_no_wait_when_every_host_is_reachable(hosts):
    hosts.create("a", 443, None, True)
    waits = []
    CertificateCheckUseCase(hosts, ScriptedChecker({"a": [OK]}), SpyNotifications(), [300, 600], sleep=waits.append).run_all_active()
    assert waits == []


def test_without_retry_delays_unreachable_is_stored_immediately(hosts):
    host = hosts.create("a", 443, None, True)
    waits = []
    summary = CertificateCheckUseCase(hosts, ScriptedChecker({"a": [DOWN]}), SpyNotifications(), sleep=waits.append).run_all_active()
    assert waits == []
    assert summary.unreachable == 1
    assert hosts.get_by_id(host.id).status == DOWN


def test_manual_checks_do_not_wait_for_retries(client, auth_headers, monkeypatch):
    from app.api.dependencies import get_certificate_checker
    monkeypatch.setattr("time.sleep", lambda seconds: pytest.fail("a manual check must not wait"))
    client.app.dependency_overrides[get_certificate_checker] = lambda: ScriptedChecker({"a": [DOWN]})
    host_id = client.post("/hosts", json={"hostname": "a"}, headers=auth_headers).json()["id"]
    assert client.post("/checks/run", headers=auth_headers).json()["unreachable"] == 1
    assert client.post(f"/checks/hosts/{host_id}/run", headers=auth_headers).json()["status"] == "UNREACHABLE"


def test_host_deleted_during_its_check_does_not_stop_the_run(client, auth_headers, hosts):
    first = hosts.create("a", 443, None, True)
    hosts.create("b", 443, None, True)

    def delete_first(host):
        if host.id == first.id:
            assert client.delete(f"/hosts/{first.id}", headers=auth_headers).status_code == 200

    summary = CertificateCheckUseCase(hosts, ScriptedChecker({"a": [OK], "b": [OK]}, delete_first), SpyNotifications()).run_all_active()
    assert (summary.total, summary.ok, summary.error) == (1, 1, 0)


def test_host_changes_made_while_waiting_are_respected(client, auth_headers, hosts):
    disabled = hosts.create("a", 443, None, True)
    renamed = hosts.create("b", 443, None, True)

    def edit_hosts(seconds):
        client.put(f"/hosts/{disabled.id}", json={"active": False}, headers=auth_headers)
        client.put(f"/hosts/{renamed.id}", json={"hostname": "new"}, headers=auth_headers)

    checker = ScriptedChecker({"a": [DOWN], "b": [DOWN], "new": [OK]})
    summary = CertificateCheckUseCase(hosts, checker, SpyNotifications(), [300], sleep=edit_hosts).run_all_active()
    assert checker.checked == ["a", "b", "new"]
    assert (summary.total, summary.ok, summary.unreachable) == (1, 1, 0)


def test_unexpected_failure_with_one_host_does_not_stop_the_run(hosts):
    hosts.create("a", 443, None, True)
    hosts.create("b", 443, None, True)

    def fail_first(host):
        if host.hostname == "a":
            raise RuntimeError("boom")

    summary = CertificateCheckUseCase(hosts, ScriptedChecker({"a": [OK], "b": [OK]}, fail_first), SpyNotifications()).run_all_active()
    assert (summary.total, summary.ok, summary.error) == (2, 1, 1)


def test_row_deleted_between_read_and_commit_is_reported_as_not_found(hosts):
    from sqlalchemy import event, text
    host = hosts.create("a", 443, None, True)
    result = ScriptedChecker({"a": [OK]}).check(host)

    def delete_row(session, *args):
        session.connection().execute(text("DELETE FROM hosts"))

    event.listen(hosts.session, "before_flush", delete_row)
    with pytest.raises(ResourceNotFoundError):
        hosts.update_check_result(host.id, result)
    event.remove(hosts.session, "before_flush", delete_row)
    assert len(hosts.list()) == 1  # Rolled back: the session is still usable.
