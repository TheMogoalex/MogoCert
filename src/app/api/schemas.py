from __future__ import annotations

import ipaddress
import re
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
from pydantic.json_schema import SkipJsonSchema

from app.domain.enums import CertificateStatus

_HOSTNAME_RE = re.compile(r"^[A-Za-z0-9.-]+$")
Port = Annotated[int, Field(ge=1, le=65535)]


def normalize_hostname(value: str) -> str:
    hostname = value.strip().lower().rstrip(".")
    if not hostname:
        raise ValueError("hostname is required")
    if "://" in hostname or "/" in hostname:
        raise ValueError("hostname must not include a scheme or path")
    try:
        ipaddress.ip_address(hostname)
        return hostname
    except ValueError:
        pass
    if len(hostname) > 253 or not _HOSTNAME_RE.match(hostname):
        raise ValueError("hostname must be a valid hostname or IP address")
    labels = hostname.split(".")
    if any(not label or len(label) > 63 or label.startswith("-") or label.endswith("-") for label in labels):
        raise ValueError("hostname must be a valid hostname or IP address")
    return hostname


class UpdateModel(BaseModel):
    """Base for partial updates: a field may be omitted, but only the description may be null."""

    @field_validator("hostname", "port", "email", "chat_id", "active", mode="before", check_fields=False)
    @classmethod
    def reject_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("must not be null; omit the field to keep its current value")
        return value


class ErrorResponse(BaseModel):
    error: str
    message: str
    details: list[dict[str, object]] | None = None


class HealthResponse(BaseModel):
    status: str
    database: str


class VersionResponse(BaseModel):
    name: str
    version: str


class MessageResponse(BaseModel):
    status: str


class HostCreate(BaseModel):
    hostname: str
    port: Port = 443
    description: str | None = None
    active: bool = True

    @field_validator("hostname")
    @classmethod
    def validate_hostname(cls, value: str) -> str:
        return normalize_hostname(value)


class HostUpdate(UpdateModel):
    hostname: str | SkipJsonSchema[None] = None
    port: Port | SkipJsonSchema[None] = None
    description: str | None = None
    active: bool | SkipJsonSchema[None] = None

    @field_validator("hostname")
    @classmethod
    def validate_hostname(cls, value: str) -> str:
        return normalize_hostname(value)


class HostRead(BaseModel):
    id: int
    hostname: str
    port: int
    description: str | None
    active: bool
    created_at: datetime
    updated_at: datetime
    last_checked_at: datetime | None
    certificate_issued_at: datetime | None
    certificate_expires_at: datetime | None
    certificate_days_remaining: int | None
    status: CertificateStatus | None
    last_error: str | None
    model_config = ConfigDict(from_attributes=True)


class NotificationEmailCreate(BaseModel):
    email: EmailStr
    description: str | None = None
    active: bool = True

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).lower()


class NotificationEmailUpdate(UpdateModel):
    email: EmailStr | SkipJsonSchema[None] = None
    description: str | None = None
    active: bool | SkipJsonSchema[None] = None

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: EmailStr) -> str:
        return str(value).lower()


class NotificationEmailRead(BaseModel):
    id: int
    email: str
    description: str | None
    active: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class TelegramChatCreate(BaseModel):
    chat_id: str
    description: str | None = None
    active: bool = True

    @field_validator("chat_id")
    @classmethod
    def validate_chat_id(cls, value: str) -> str:
        chat_id = value.strip()
        if not chat_id:
            raise ValueError("chat_id is required")
        return chat_id


class TelegramChatUpdate(UpdateModel):
    chat_id: str | SkipJsonSchema[None] = None
    description: str | None = None
    active: bool | SkipJsonSchema[None] = None

    @field_validator("chat_id")
    @classmethod
    def validate_chat_id(cls, value: str) -> str:
        chat_id = value.strip()
        if not chat_id:
            raise ValueError("chat_id is required")
        return chat_id


class TelegramChatRead(BaseModel):
    id: int
    chat_id: str
    description: str | None
    active: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)


class CheckSummaryRead(BaseModel):
    total: int
    notify: bool
    checked_at: datetime
    ok: int
    expiring_soon: int
    expired: int
    unreachable: int
    error: int
    model_config = ConfigDict(from_attributes=True)
