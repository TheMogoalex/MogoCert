from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from app.domain.enums import CertificateStatus
from app.domain.time import utc_now


@dataclass(slots=True)
class Host:
    id: int | None
    hostname: str
    port: int
    description: str | None
    active: bool
    created_at: datetime
    updated_at: datetime
    last_checked_at: datetime | None = None
    certificate_issued_at: datetime | None = None
    certificate_expires_at: datetime | None = None
    certificate_days_remaining: int | None = None
    status: CertificateStatus | None = None
    last_error: str | None = None


@dataclass(slots=True)
class NotificationEmail:
    id: int | None
    email: str
    description: str | None
    active: bool
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class TelegramChat:
    id: int | None
    chat_id: str
    description: str | None
    active: bool
    created_at: datetime
    updated_at: datetime


@dataclass(slots=True)
class CertificateCheckResult:
    issued_at: datetime | None
    expires_at: datetime | None
    days_remaining: int | None
    checked_at: datetime
    status: CertificateStatus
    error: str | None = None


@dataclass(slots=True)
class CheckSummary:
    total: int
    notify: bool
    checked_at: datetime = field(default_factory=utc_now)
    ok: int = 0
    expiring_soon: int = 0
    expired: int = 0
    unreachable: int = 0
    error: int = 0

    def register(self, status: CertificateStatus) -> None:
        if status == CertificateStatus.OK:
            self.ok += 1
        elif status == CertificateStatus.EXPIRING_SOON:
            self.expiring_soon += 1
        elif status == CertificateStatus.EXPIRED:
            self.expired += 1
        elif status == CertificateStatus.UNREACHABLE:
            self.unreachable += 1
        else:
            self.error += 1
