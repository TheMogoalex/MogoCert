from __future__ import annotations

from enum import StrEnum


class CertificateStatus(StrEnum):
    OK = "OK"
    EXPIRING_SOON = "EXPIRING_SOON"
    EXPIRED = "EXPIRED"
    UNREACHABLE = "UNREACHABLE"
    ERROR = "ERROR"
