from __future__ import annotations

import logging
import time
from collections.abc import Callable, Sequence

from app.application.ports import CertificateChecker, HostRepository, NotificationServicePort
from app.domain.enums import CertificateStatus
from app.domain.exceptions import ResourceNotFoundError
from app.domain.models import CertificateCheckResult, CheckSummary, Host

logger = logging.getLogger(__name__)


class CertificateCheckUseCase:
    def __init__(self, hosts: HostRepository, checker: CertificateChecker, notifications: NotificationServicePort, retry_delays_seconds: Sequence[int] = (), sleep: Callable[[float], None] = time.sleep):
        self.hosts = hosts
        self.checker = checker
        self.notifications = notifications
        self.retry_delays_seconds = tuple(retry_delays_seconds)
        self.sleep = sleep

    def run_all_active(self, notify: bool = True) -> CheckSummary:
        """Check every active host, then retry only the unreachable ones together.

        Each retry delay is waited once per round, not once per host.
        """
        pending = self.hosts.list_active()
        summary = CheckSummary(total=len(pending), notify=notify)
        logger.info("Certificate check started", extra={"hosts_total": len(pending), "notify": notify})
        pending = self._run_round(pending, summary, last_round=not self.retry_delays_seconds)
        for retry, delay in enumerate(self.retry_delays_seconds, start=1):
            if not pending:
                break
            logger.warning("Retrying unreachable hosts: count=%s retry=%s wait_seconds=%s", len(pending), retry, delay)
            self.sleep(delay)
            pending = self._run_round(pending, summary, last_round=retry == len(self.retry_delays_seconds))
        logger.info("Certificate check finished: total=%s ok=%s expiring_soon=%s expired=%s unreachable=%s error=%s", summary.total, summary.ok, summary.expiring_soon, summary.expired, summary.unreachable, summary.error)
        return summary

    def run_host(self, host_id: int, notify: bool = True) -> Host:
        host = self.hosts.get_by_id(host_id)
        if host is None:
            raise ResourceNotFoundError("host")
        logger.info("Single certificate check started for host_id=%s notify=%s", host_id, notify)
        checked_host = self._store_and_notify(host, self.checker.check(host), notify)
        logger.info("Single certificate check finished for host_id=%s status=%s", host_id, checked_host.status)
        return checked_host

    def _run_round(self, hosts: list[Host], summary: CheckSummary, last_round: bool) -> list[Host]:
        """Check the given hosts and return the unreachable ones left for the next round.

        A problem with one host never stops the others from being checked.
        """
        unreachable: list[Host] = []
        for listed_host in hosts:
            try:
                # The host may have been edited, disabled or deleted since it was listed.
                host = self.hosts.get_by_id(listed_host.id or 0)
                if host is None or not host.active:
                    self._skip(listed_host, summary)
                    continue
                result = self.checker.check(host)
                if result.status == CertificateStatus.UNREACHABLE and not last_round:
                    unreachable.append(host)
                    continue
                checked_host = self._store_and_notify(host, result, summary.notify)
            except ResourceNotFoundError:
                self._skip(listed_host, summary)
            except Exception:
                logger.exception("Unexpected error while checking host_id=%s hostname=%s port=%s", listed_host.id, listed_host.hostname, listed_host.port)
                summary.register(CertificateStatus.ERROR)
            else:
                if checked_host.status is not None:
                    summary.register(checked_host.status)
        return unreachable

    def _skip(self, host: Host, summary: CheckSummary) -> None:
        logger.info("Host deleted or disabled during the check, skipping host_id=%s hostname=%s port=%s", host.id, host.hostname, host.port)
        summary.total -= 1

    def _store_and_notify(self, host: Host, result: CertificateCheckResult, notify: bool) -> Host:
        checked_host = self.hosts.update_check_result(host.id or 0, result)
        if notify and checked_host.status in {CertificateStatus.EXPIRING_SOON, CertificateStatus.EXPIRED, CertificateStatus.UNREACHABLE, CertificateStatus.ERROR}:
            self._notify_safely(checked_host)
        return checked_host

    def _notify_safely(self, host: Host) -> None:
        try:
            self.notifications.notify_host_issue(host)
        except Exception:
            logger.exception("Notification failed for host_id=%s hostname=%s port=%s", host.id, host.hostname, host.port)
