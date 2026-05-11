from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

from app.domain.enums import CertificateStatus
from app.domain.time import ensure_utc, utc_now
from app.infrastructure.db.database import Base


class UTCDateTime(TypeDecorator):
    impl = String(35)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: object) -> str | None:
        if value is None:
            return None
        return ensure_utc(value).isoformat()

    def process_result_value(self, value: str | None, dialect: object) -> datetime | None:
        if value is None:
            return None
        return ensure_utc(datetime.fromisoformat(value.replace("Z", "+00:00")))


class HostORM(Base):
    __tablename__ = "hosts"
    __table_args__ = (UniqueConstraint("hostname", "port", name="uq_hosts_hostname_port"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    hostname: Mapped[str] = mapped_column(String(253), nullable=False, index=True)
    port: Mapped[int] = mapped_column(Integer, nullable=False, default=443)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    last_checked_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    certificate_issued_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    certificate_expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    certificate_days_remaining: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)


class NotificationEmailORM(Base):
    __tablename__ = "notification_emails"
    __table_args__ = (UniqueConstraint("email", name="uq_notification_emails_email"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(320), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)


class TelegramChatORM(Base):
    __tablename__ = "notification_telegram_chats"
    __table_args__ = (UniqueConstraint("chat_id", name="uq_notification_telegram_chats_chat_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    chat_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)


def host_to_domain(row: HostORM):
    from app.domain.models import Host
    return Host(id=row.id, hostname=row.hostname, port=row.port, description=row.description, active=row.active, created_at=row.created_at, updated_at=row.updated_at, last_checked_at=row.last_checked_at, certificate_issued_at=row.certificate_issued_at, certificate_expires_at=row.certificate_expires_at, certificate_days_remaining=row.certificate_days_remaining, status=CertificateStatus(row.status) if row.status else None, last_error=row.last_error)


def email_to_domain(row: NotificationEmailORM):
    from app.domain.models import NotificationEmail
    return NotificationEmail(id=row.id, email=row.email, description=row.description, active=row.active, created_at=row.created_at, updated_at=row.updated_at)


def telegram_chat_to_domain(row: TelegramChatORM):
    from app.domain.models import TelegramChat
    return TelegramChat(id=row.id, chat_id=row.chat_id, description=row.description, active=row.active, created_at=row.created_at, updated_at=row.updated_at)
