from __future__ import annotations

import http.client
import socket
import ssl
import threading
from datetime import timedelta
from types import SimpleNamespace

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

from app.config.settings import Settings
from app.domain.enums import CertificateStatus
from app.domain.models import Host
from app.domain.time import utc_now
from app.infrastructure.notifications.notification_service import NotificationService
from app.infrastructure.notifications.smtp_notifier import SMTPNotifier
from app.infrastructure.notifications.telegram_notifier import TelegramNotifier
from app.infrastructure.ssl.certificate_checker import SSLCertificateChecker


def make_host(port: int = 443) -> Host:
    now = utc_now()
    return Host(id=1, hostname="localhost", port=port, description=None, active=True, created_at=now, updated_at=now, status=CertificateStatus.EXPIRED)


class FakeChannel:
    def __init__(self, fails: bool = False):
        self.fails = fails
        self.recipients = []

    def send(self, recipients, *args):
        if self.fails:
            raise OSError("channel down")
        self.recipients.extend(recipients)


@pytest.mark.parametrize("failing", ["smtp", "telegram"])
def test_a_failing_channel_does_not_block_the_other(failing):
    smtp, telegram = FakeChannel(failing == "smtp"), FakeChannel(failing == "telegram")
    emails = SimpleNamespace(list_active=lambda: [SimpleNamespace(email="ops@example.com")])
    chats = SimpleNamespace(list_active=lambda: [SimpleNamespace(chat_id="1")])
    NotificationService(emails, chats, smtp, telegram).notify_host_issue(make_host())
    assert smtp.recipients == ([] if failing == "smtp" else ["ops@example.com"])
    assert telegram.recipients == ([] if failing == "telegram" else ["1"])


@pytest.mark.parametrize("error", [OSError("HTTP Error 400"), http.client.InvalidURL("/botsecret-token/sendMessage")])
def test_a_failing_telegram_chat_does_not_block_the_rest(monkeypatch, caplog, error):
    notifier = TelegramNotifier(Settings(telegram_enabled=True, telegram_bot_token="secret-token"))
    sent = []

    def send_one(token, chat_id, message):
        if chat_id == "bad":
            raise error
        sent.append(chat_id)

    monkeypatch.setattr(notifier, "_send_one", send_one)
    notifier.send(["bad", "good"], "message")
    assert sent == ["good"]
    assert "chat_id=bad" in caplog.text
    assert "secret-token" not in caplog.text


@pytest.fixture()
def self_signed(tmp_path):
    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
    now = utc_now()
    builder = x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(1)
    builder = builder.not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=30, hours=1))
    builder = builder.add_extension(x509.SubjectAlternativeName([x509.DNSName("localhost")]), critical=False)
    builder = builder.add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
    path = tmp_path / "server.pem"
    path.write_bytes(builder.sign(key, hashes.SHA256()).public_bytes(serialization.Encoding.PEM) + key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    return path


@pytest.fixture()
def tls_server(self_signed):
    """Starts a one-connection TLS server, optionally behind a minimal SMTP STARTTLS dialogue."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(self_signed)
    # Listen on the address that "localhost" resolves to first (IPv4 or IPv6) to avoid slow fallbacks.
    family, _, _, _, address = socket.getaddrinfo("localhost", 0, type=socket.SOCK_STREAM)[0]
    listener = socket.create_server(address[:2], family=family)
    listener.settimeout(10)
    commands = []

    def serve(smtp):
        try:
            connection, _ = listener.accept()
            connection.settimeout(10)
            if smtp:
                reader = connection.makefile("rb")
                connection.sendall(b"220 test\r\n")
                reader.readline()
                connection.sendall(b"250-test\r\n250 STARTTLS\r\n")
                reader.readline()
                connection.sendall(b"220 go\r\n")
            with context.wrap_socket(connection, server_side=True) as tls:
                reader = tls.makefile("rb")
                while smtp and (line := reader.readline()):
                    command = line.split()[0].upper().decode()
                    commands.append(command)
                    replies = {"EHLO": b"250-test\r\n250 AUTH PLAIN\r\n", "AUTH": b"235 ok\r\n", "DATA": b"354 go\r\n", "QUIT": b"221 bye\r\n"}
                    tls.sendall(replies.get(command, b"250 ok\r\n"))
                    if command == "DATA":
                        while reader.readline() != b".\r\n":
                            pass
                        tls.sendall(b"250 ok\r\n")
        except OSError:
            pass

    threads = []

    def start(smtp):
        thread = threading.Thread(target=serve, args=(smtp,), daemon=True)
        thread.start()
        threads.append(thread)
        return listener.getsockname()[1]

    yield SimpleNamespace(start=start, commands=commands, join=lambda: [thread.join(10) for thread in threads])
    listener.close()


def smtp_notifier(port: int) -> SMTPNotifier:
    return SMTPNotifier(Settings(smtp_enabled=True, smtp_host="localhost", smtp_port=port, smtp_username="user", smtp_password="pass", smtp_from_email="from@example.com", smtp_use_tls=True))


def test_smtp_rejects_an_untrusted_server_before_sending_credentials(tls_server):
    port = tls_server.start(smtp=True)
    with pytest.raises(ssl.SSLCertVerificationError):
        smtp_notifier(port).send(["ops@example.com"], "subject", "message")
    tls_server.join()
    assert tls_server.commands == []


def test_smtp_sends_through_a_trusted_server(tls_server, self_signed, monkeypatch):
    monkeypatch.setenv("SSL_CERT_FILE", str(self_signed))
    port = tls_server.start(smtp=True)
    smtp_notifier(port).send(["ops@example.com"], "subject", "message")
    tls_server.join()
    assert "AUTH" in tls_server.commands and "DATA" in tls_server.commands


def test_checker_reads_dates_from_a_self_signed_certificate(tls_server):
    result = SSLCertificateChecker(7, timeout_seconds=5).check(make_host(tls_server.start(smtp=False)))
    assert result.status == CertificateStatus.OK
    assert result.days_remaining == 30


def test_checker_tries_a_failing_connection_once_and_reports_unreachable(monkeypatch):
    attempts = []

    def refuse(address, timeout):
        attempts.append(address)
        raise ConnectionRefusedError("refused")

    monkeypatch.setattr(socket, "create_connection", refuse)
    result = SSLCertificateChecker(7).check(make_host())
    assert attempts == [("localhost", 443)]
    assert result.status == CertificateStatus.UNREACHABLE
    assert result.error == "refused"
