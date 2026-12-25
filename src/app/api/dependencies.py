from __future__ import annotations

from collections.abc import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from app.application.services import HostService, NotificationEmailService, TelegramChatService
from app.application.use_cases import CertificateCheckUseCase
from app.config.settings import Settings, get_settings
from app.infrastructure.db.database import get_session
from app.infrastructure.db.repositories import SQLAlchemyHostRepository, SQLAlchemyNotificationEmailRepository, SQLAlchemyTelegramChatRepository
from app.infrastructure.notifications.notification_service import NotificationService
from app.infrastructure.notifications.smtp_notifier import SMTPNotifier
from app.infrastructure.notifications.telegram_notifier import TelegramNotifier
from app.infrastructure.ssl.certificate_checker import SSLCertificateChecker


def get_db() -> Generator[Session, None, None]:
    yield from get_session()


def get_host_repository(db: Session = Depends(get_db)) -> SQLAlchemyHostRepository:
    return SQLAlchemyHostRepository(db)


def get_email_repository(db: Session = Depends(get_db)) -> SQLAlchemyNotificationEmailRepository:
    return SQLAlchemyNotificationEmailRepository(db)


def get_telegram_chat_repository(db: Session = Depends(get_db)) -> SQLAlchemyTelegramChatRepository:
    return SQLAlchemyTelegramChatRepository(db)


def get_host_service(hosts: SQLAlchemyHostRepository = Depends(get_host_repository)) -> HostService:
    return HostService(hosts)


def get_email_service(recipients: SQLAlchemyNotificationEmailRepository = Depends(get_email_repository)) -> NotificationEmailService:
    return NotificationEmailService(recipients)


def get_telegram_chat_service(chats: SQLAlchemyTelegramChatRepository = Depends(get_telegram_chat_repository)) -> TelegramChatService:
    return TelegramChatService(chats)


def get_certificate_checker(settings: Settings = Depends(get_settings)) -> SSLCertificateChecker:
    return SSLCertificateChecker(settings.cert_expiry_threshold_days)


def get_notification_service(emails: SQLAlchemyNotificationEmailRepository = Depends(get_email_repository), chats: SQLAlchemyTelegramChatRepository = Depends(get_telegram_chat_repository), settings: Settings = Depends(get_settings)) -> NotificationService:
    return NotificationService(emails, chats, SMTPNotifier(settings), TelegramNotifier(settings))


def get_check_use_case(hosts: SQLAlchemyHostRepository = Depends(get_host_repository), checker: SSLCertificateChecker = Depends(get_certificate_checker), notifications: NotificationService = Depends(get_notification_service)) -> CertificateCheckUseCase:
    # No retry delays here: an HTTP request must not stay open for minutes. Only the daily check retries.
    return CertificateCheckUseCase(hosts, checker, notifications)
