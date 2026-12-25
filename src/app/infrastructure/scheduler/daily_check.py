from __future__ import annotations

import logging

from app.application.use_cases import CertificateCheckUseCase
from app.config.settings import get_settings
from app.infrastructure.db.database import get_session_factory, init_db
from app.infrastructure.db.repositories import SQLAlchemyHostRepository, SQLAlchemyNotificationEmailRepository, SQLAlchemyTelegramChatRepository
from app.infrastructure.logging.setup import setup_logging
from app.infrastructure.notifications.notification_service import NotificationService
from app.infrastructure.notifications.smtp_notifier import SMTPNotifier
from app.infrastructure.notifications.telegram_notifier import TelegramNotifier
from app.infrastructure.ssl.certificate_checker import SSLCertificateChecker

logger = logging.getLogger(__name__)


def run_daily_check() -> None:
    settings = get_settings()
    setup_logging(settings)
    init_db()
    session = get_session_factory()()
    try:
        hosts = SQLAlchemyHostRepository(session)
        emails = SQLAlchemyNotificationEmailRepository(session)
        chats = SQLAlchemyTelegramChatRepository(session)
        checker = SSLCertificateChecker(settings.cert_expiry_threshold_days)
        notifications = NotificationService(emails, chats, SMTPNotifier(settings), TelegramNotifier(settings))
        use_case = CertificateCheckUseCase(hosts, checker, notifications, settings.retry_delays_seconds)
        use_case.run_all_active(notify=True)
    finally:
        session.close()


if __name__ == "__main__":
    run_daily_check()
