from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.domain.exceptions import DuplicateResourceError, ResourceNotFoundError
from app.domain.models import CertificateCheckResult, Host, NotificationEmail, TelegramChat
from app.domain.time import utc_now
from app.infrastructure.db.models import HostORM, NotificationEmailORM, TelegramChatORM, email_to_domain, host_to_domain, telegram_chat_to_domain


class SQLAlchemyHostRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, hostname: str, port: int, description: str | None, active: bool) -> Host:
        row = HostORM(hostname=hostname, port=port, description=description, active=active)
        self.session.add(row)
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise DuplicateResourceError("host_already_exists", "A host with this hostname and port already exists.") from exc
        self.session.refresh(row)
        return host_to_domain(row)

    def list(self) -> list[Host]:
        rows = self.session.scalars(select(HostORM).order_by(HostORM.hostname, HostORM.port)).all()
        return [host_to_domain(row) for row in rows]

    def list_active(self) -> list[Host]:
        rows = self.session.scalars(select(HostORM).where(HostORM.active.is_(True)).order_by(HostORM.hostname, HostORM.port)).all()
        return [host_to_domain(row) for row in rows]

    def get_by_id(self, host_id: int) -> Host | None:
        row = self.session.get(HostORM, host_id, populate_existing=True)
        return host_to_domain(row) if row else None

    def get_by_hostname_port(self, hostname: str, port: int) -> Host | None:
        row = self.session.scalar(select(HostORM).where(HostORM.hostname == hostname, HostORM.port == port))
        return host_to_domain(row) if row else None

    def update(self, host_id: int, data: dict[str, object], clear_check_result: bool = False) -> Host:
        row = self.session.get(HostORM, host_id)
        if row is None:
            raise ResourceNotFoundError("host")
        for field in ("hostname", "port", "description", "active"):
            if field in data:
                setattr(row, field, data[field])
        if clear_check_result:
            for field in ("last_checked_at", "certificate_issued_at", "certificate_expires_at", "certificate_days_remaining", "status", "last_error"):
                setattr(row, field, None)
        row.updated_at = utc_now()
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise DuplicateResourceError("host_already_exists", "A host with this hostname and port already exists.") from exc
        self.session.refresh(row)
        return host_to_domain(row)

    def delete(self, host_id: int) -> None:
        row = self.session.get(HostORM, host_id)
        if row is None:
            raise ResourceNotFoundError("host")
        self.session.delete(row)
        self.session.commit()

    def update_check_result(self, host_id: int, result: CertificateCheckResult) -> Host:
        row = self.session.get(HostORM, host_id, populate_existing=True)
        if row is None:
            raise ResourceNotFoundError("host")
        row.last_checked_at = result.checked_at
        row.certificate_issued_at = result.issued_at
        row.certificate_expires_at = result.expires_at
        row.certificate_days_remaining = result.days_remaining
        row.status = result.status.value
        row.last_error = result.error
        row.updated_at = utc_now()
        try:
            self.session.commit()
        except StaleDataError as exc:
            self.session.rollback()
            raise ResourceNotFoundError("host") from exc
        except SQLAlchemyError:
            self.session.rollback()
            raise
        self.session.refresh(row)
        return host_to_domain(row)


class SQLAlchemyNotificationEmailRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, email: str, description: str | None, active: bool) -> NotificationEmail:
        row = NotificationEmailORM(email=email, description=description, active=active)
        self.session.add(row)
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise DuplicateResourceError("email_already_exists", "A notification email with this address already exists.") from exc
        self.session.refresh(row)
        return email_to_domain(row)

    def list(self) -> list[NotificationEmail]:
        rows = self.session.scalars(select(NotificationEmailORM).order_by(NotificationEmailORM.email)).all()
        return [email_to_domain(row) for row in rows]

    def list_active(self) -> list[NotificationEmail]:
        rows = self.session.scalars(select(NotificationEmailORM).where(NotificationEmailORM.active.is_(True)).order_by(NotificationEmailORM.email)).all()
        return [email_to_domain(row) for row in rows]

    def get_by_id(self, recipient_id: int) -> NotificationEmail | None:
        row = self.session.get(NotificationEmailORM, recipient_id)
        return email_to_domain(row) if row else None

    def get_by_email(self, email: str) -> NotificationEmail | None:
        row = self.session.scalar(select(NotificationEmailORM).where(NotificationEmailORM.email == email))
        return email_to_domain(row) if row else None

    def update(self, recipient_id: int, data: dict[str, object]) -> NotificationEmail:
        row = self.session.get(NotificationEmailORM, recipient_id)
        if row is None:
            raise ResourceNotFoundError("notification_email")
        for field in ("email", "description", "active"):
            if field in data:
                setattr(row, field, data[field])
        row.updated_at = utc_now()
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise DuplicateResourceError("email_already_exists", "A notification email with this address already exists.") from exc
        self.session.refresh(row)
        return email_to_domain(row)

    def delete(self, recipient_id: int) -> None:
        row = self.session.get(NotificationEmailORM, recipient_id)
        if row is None:
            raise ResourceNotFoundError("notification_email")
        self.session.delete(row)
        self.session.commit()


class SQLAlchemyTelegramChatRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, chat_id: str, description: str | None, active: bool) -> TelegramChat:
        row = TelegramChatORM(chat_id=chat_id, description=description, active=active)
        self.session.add(row)
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise DuplicateResourceError("telegram_chat_already_exists", "A Telegram chat with this chat ID already exists.") from exc
        self.session.refresh(row)
        return telegram_chat_to_domain(row)

    def list(self) -> list[TelegramChat]:
        rows = self.session.scalars(select(TelegramChatORM).order_by(TelegramChatORM.chat_id)).all()
        return [telegram_chat_to_domain(row) for row in rows]

    def list_active(self) -> list[TelegramChat]:
        rows = self.session.scalars(select(TelegramChatORM).where(TelegramChatORM.active.is_(True)).order_by(TelegramChatORM.chat_id)).all()
        return [telegram_chat_to_domain(row) for row in rows]

    def get_by_id(self, recipient_id: int) -> TelegramChat | None:
        row = self.session.get(TelegramChatORM, recipient_id)
        return telegram_chat_to_domain(row) if row else None

    def get_by_chat_id(self, chat_id: str) -> TelegramChat | None:
        row = self.session.scalar(select(TelegramChatORM).where(TelegramChatORM.chat_id == chat_id))
        return telegram_chat_to_domain(row) if row else None

    def update(self, recipient_id: int, data: dict[str, object]) -> TelegramChat:
        row = self.session.get(TelegramChatORM, recipient_id)
        if row is None:
            raise ResourceNotFoundError("notification_telegram_chat")
        for field in ("chat_id", "description", "active"):
            if field in data:
                setattr(row, field, data[field])
        row.updated_at = utc_now()
        try:
            self.session.commit()
        except IntegrityError as exc:
            self.session.rollback()
            raise DuplicateResourceError("telegram_chat_already_exists", "A Telegram chat with this chat ID already exists.") from exc
        self.session.refresh(row)
        return telegram_chat_to_domain(row)

    def delete(self, recipient_id: int) -> None:
        row = self.session.get(TelegramChatORM, recipient_id)
        if row is None:
            raise ResourceNotFoundError("notification_telegram_chat")
        self.session.delete(row)
        self.session.commit()
