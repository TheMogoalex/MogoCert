from __future__ import annotations

from datetime import timedelta

from app.application.services import calculate_certificate_status
from app.domain.enums import CertificateStatus
from app.domain.models import CertificateCheckResult
from app.domain.time import utc_now


def test_certificate_status_calculation():
    assert calculate_certificate_status(10, 7) == CertificateStatus.OK
    assert calculate_certificate_status(7, 7) == CertificateStatus.EXPIRING_SOON
    assert calculate_certificate_status(0, 7) == CertificateStatus.EXPIRING_SOON
    assert calculate_certificate_status(-1, 7) == CertificateStatus.EXPIRED


class FakeChecker:
    def check(self, host):
        now = utc_now()
        return CertificateCheckResult(issued_at=now - timedelta(days=30), expires_at=now + timedelta(days=2), days_remaining=2, checked_at=now, status=CertificateStatus.EXPIRING_SOON)


class SpyNotificationService:
    def __init__(self):
        self.calls = 0

    def notify_host_issue(self, host):
        self.calls += 1


def test_notify_false_does_not_call_notifiers(client, auth_headers):
    from app.api.dependencies import get_certificate_checker, get_notification_service
    spy = SpyNotificationService()
    client.app.dependency_overrides[get_certificate_checker] = lambda: FakeChecker()
    client.app.dependency_overrides[get_notification_service] = lambda: spy
    created = client.post("/hosts", json={"hostname": "example.com"}, headers=auth_headers)
    assert created.status_code == 201
    response = client.post("/checks/run?notify=false", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["expiring_soon"] == 1
    assert spy.calls == 0
