from __future__ import annotations

import logging

from app.application.ports import CertificateChecker, HostRepository, NotificationServicePort
from app.domain.enums import CertificateStatus
from app.domain.exceptions import ResourceNotFoundError
from app.domain.models import CheckSummary, Host

logger = logging.getLogger(__name__)


class CertificateCheckUseCase:
    def __init__(self, hosts: HostRepository, checker: CertificateChecker, notifications: NotificationServicePort):
        self.hosts = hosts
        self.checker = checker
        self.notifications = notifications

    def run_all_active(self, notify: bool = True) -> CheckSummary:
        active_hosts = self.hosts.list_active()
        summary = CheckSummary(total=len(active_hosts), notify=notify)
        logger.info("Certificate check started", extra={"hosts_total": len(active_hosts), "notify": notify})
        for host in active_hosts:
            checked_host = self._check_and_store(host, notify)
            if checked_host.status is not None:
                summary.register(checked_host.status)
        logger.info("Certificate check finished: total=%s ok=%s expiring_soon=%s expired=%s unreachable=%s error=%s", summary.total, summary.ok, summary.expiring_soon, summary.expired, summary.unreachable, summary.error)
        return summary

    def run_host(self, host_id: int, notify: bool = True) -> Host:
        host = self.hosts.get_by_id(host_id)
        if host is None:
            raise ResourceNotFoundError("host")
        logger.info("Single certificate check started for host_id=%s notify=%s", host_id, notify)
        checked_host = self._check_and_store(host, notify)
        logger.info("Single certificate check finished for host_id=%s status=%s", host_id, checked_host.status)
        return checked_host

    def _check_and_store(self, host: Host, notify: bool) -> Host:
        try:
            result = self.checker.check(host)
            checked_host = self.hosts.update_check_result(host.id or 0, result)
            if notify and checked_host.status in {CertificateStatus.EXPIRING_SOON, CertificateStatus.EXPIRED, CertificateStatus.UNREACHABLE, CertificateStatus.ERROR}:
                self._notify_safely(checked_host)
            return checked_host
        except Exception:
            logger.exception("Unexpected error while checking host_id=%s hostname=%s port=%s", host.id, host.hostname, host.port)
            raise

    def _notify_safely(self, host: Host) -> None:
        try:
            self.notifications.notify_host_issue(host)
        except Exception:
            logger.exception("Notification failed for host_id=%s hostname=%s port=%s", host.id, host.hostname, host.port)
