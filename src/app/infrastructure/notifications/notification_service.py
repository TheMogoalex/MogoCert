from __future__ import annotations

import logging
from collections.abc import Callable

from app.application.ports import NotificationEmailRepository, TelegramChatRepository
from app.domain.enums import CertificateStatus
from app.domain.models import Host
from app.infrastructure.notifications.smtp_notifier import SMTPNotifier
from app.infrastructure.notifications.telegram_notifier import TelegramNotifier

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, emails: NotificationEmailRepository, chats: TelegramChatRepository, smtp: SMTPNotifier, telegram: TelegramNotifier):
        self.emails = emails
        self.chats = chats
        self.smtp = smtp
        self.telegram = telegram

    def notify_host_issue(self, host: Host) -> None:
        if host.status not in {CertificateStatus.EXPIRING_SOON, CertificateStatus.EXPIRED, CertificateStatus.UNREACHABLE, CertificateStatus.ERROR}:
            return
        subject = self._subject(host)
        message = self._message(host)
        email_recipients = [recipient.email for recipient in self.emails.list_active()]
        telegram_chats = [recipient.chat_id for recipient in self.chats.list_active()]
        self._send_safely("SMTP", host, lambda: self.smtp.send(email_recipients, subject, message))
        self._send_safely("Telegram", host, lambda: self.telegram.send(telegram_chats, message))
        logger.info("Notification processed for host_id=%s status=%s", host.id, host.status)

    def _send_safely(self, channel: str, host: Host, send: Callable[[], None]) -> None:
        """Send through one channel without letting its failure block the others."""
        try:
            send()
        except Exception:
            logger.exception("%s notification failed for host_id=%s hostname=%s port=%s", channel, host.id, host.hostname, host.port)

    def _subject(self, host: Host) -> str:
        return f"MogoCert alert: {host.hostname}:{host.port} is {host.status}"

    def _message(self, host: Host) -> str:
        lines = [f"MogoCert certificate alert", f"Host: {host.hostname}:{host.port}", f"Status: {host.status}"]
        if host.certificate_days_remaining is not None:
            lines.append(f"Days remaining: {host.certificate_days_remaining}")
        if host.certificate_issued_at is not None:
            lines.append(f"Issued at: {host.certificate_issued_at.isoformat()}")
        if host.certificate_expires_at is not None:
            lines.append(f"Expires at: {host.certificate_expires_at.isoformat()}")
        if host.last_checked_at is not None:
            lines.append(f"Last checked at: {host.last_checked_at.isoformat()}")
        if host.last_error:
            lines.append(f"Last error: {host.last_error}")
        return "\n".join(lines)
