from __future__ import annotations

import logging
import socket
import ssl
from datetime import datetime

from cryptography import x509

from app.application.services import calculate_certificate_status
from app.domain.enums import CertificateStatus
from app.domain.models import CertificateCheckResult, Host
from app.domain.time import ensure_utc, utc_now

logger = logging.getLogger(__name__)


class SSLCertificateChecker:
    def __init__(self, threshold_days: int, timeout_seconds: int = 15):
        self.threshold_days = threshold_days
        self.timeout_seconds = timeout_seconds

    def check(self, host: Host) -> CertificateCheckResult:
        """Check the host once. Retries are scheduled by CertificateCheckUseCase."""
        checked_at = utc_now()
        try:
            return self._check_once(host, checked_at)
        except OSError as exc:  # Includes timeouts, DNS failures and ssl.SSLError.
            logger.warning("Host unreachable host_id=%s hostname=%s port=%s error=%s", host.id, host.hostname, host.port, self._safe_error(exc))
            return CertificateCheckResult(issued_at=None, expires_at=None, days_remaining=None, checked_at=checked_at, status=CertificateStatus.UNREACHABLE, error=self._safe_error(exc))
        except Exception as exc:
            logger.exception("Unexpected certificate check error for host_id=%s hostname=%s port=%s", host.id, host.hostname, host.port)
            return CertificateCheckResult(issued_at=None, expires_at=None, days_remaining=None, checked_at=checked_at, status=CertificateStatus.ERROR, error=self._safe_error(exc))

    def _check_once(self, host: Host, checked_at: datetime) -> CertificateCheckResult:
        context = ssl._create_unverified_context()
        with socket.create_connection((host.hostname, host.port), timeout=self.timeout_seconds) as raw_socket:
            with context.wrap_socket(raw_socket, server_hostname=host.hostname) as tls_socket:
                der_certificate = tls_socket.getpeercert(binary_form=True)
        if der_certificate is None:
            return CertificateCheckResult(issued_at=None, expires_at=None, days_remaining=None, checked_at=checked_at, status=CertificateStatus.ERROR, error="No peer certificate was returned")
        certificate = x509.load_der_x509_certificate(der_certificate)
        issued_at = self._certificate_not_valid_before(certificate)
        expires_at = self._certificate_not_valid_after(certificate)
        days_remaining = (expires_at - checked_at).days
        status = calculate_certificate_status(days_remaining, self.threshold_days)
        return CertificateCheckResult(issued_at=issued_at, expires_at=expires_at, days_remaining=days_remaining, checked_at=checked_at, status=status)

    def _certificate_not_valid_before(self, certificate: x509.Certificate) -> datetime:
        value = getattr(certificate, "not_valid_before_utc", None)
        if value is not None:
            return ensure_utc(value)
        return ensure_utc(certificate.not_valid_before)

    def _certificate_not_valid_after(self, certificate: x509.Certificate) -> datetime:
        value = getattr(certificate, "not_valid_after_utc", None)
        if value is not None:
            return ensure_utc(value)
        return ensure_utc(certificate.not_valid_after)

    def _safe_error(self, exc: Exception) -> str:
        message = str(exc).strip()
        return message[:500] if message else exc.__class__.__name__
