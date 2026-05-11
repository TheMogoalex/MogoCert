from __future__ import annotations

from app.application.ports import HostRepository, NotificationEmailRepository, TelegramChatRepository
from app.domain.enums import CertificateStatus
from app.domain.exceptions import DuplicateResourceError, ResourceNotFoundError
from app.domain.models import Host, NotificationEmail, TelegramChat


def calculate_certificate_status(days_remaining: int, threshold_days: int) -> CertificateStatus:
    if days_remaining < 0:
        return CertificateStatus.EXPIRED
    if days_remaining <= threshold_days:
        return CertificateStatus.EXPIRING_SOON
    return CertificateStatus.OK


class HostService:
    def __init__(self, hosts: HostRepository):
        self.hosts = hosts

    def create_host(self, hostname: str, port: int, description: str | None, active: bool) -> Host:
        if self.hosts.get_by_hostname_port(hostname, port):
            raise DuplicateResourceError("host_already_exists", "A host with this hostname and port already exists.")
        return self.hosts.create(hostname, port, description, active)

    def list_hosts(self) -> list[Host]:
        return self.hosts.list()

    def get_host(self, host_id: int) -> Host:
        host = self.hosts.get_by_id(host_id)
        if host is None:
            raise ResourceNotFoundError("host")
        return host

    def update_host(self, host_id: int, data: dict[str, object]) -> Host:
        existing = self.get_host(host_id)
        hostname_value = data.get("hostname", existing.hostname)
        port_value = data.get("port", existing.port)
        hostname = existing.hostname if hostname_value is None else str(hostname_value)
        port = existing.port if port_value is None else int(port_value)
        duplicate = self.hosts.get_by_hostname_port(hostname, port)
        if duplicate and duplicate.id != host_id:
            raise DuplicateResourceError("host_already_exists", "A host with this hostname and port already exists.")
        return self.hosts.update(host_id, data)

    def delete_host(self, host_id: int) -> None:
        self.get_host(host_id)
        self.hosts.delete(host_id)


class NotificationEmailService:
    def __init__(self, recipients: NotificationEmailRepository):
        self.recipients = recipients

    def create_email(self, email: str, description: str | None, active: bool) -> NotificationEmail:
        if self.recipients.get_by_email(email):
            raise DuplicateResourceError("email_already_exists", "A notification email with this address already exists.")
        return self.recipients.create(email, description, active)

    def list_emails(self) -> list[NotificationEmail]:
        return self.recipients.list()

    def get_email(self, recipient_id: int) -> NotificationEmail:
        recipient = self.recipients.get_by_id(recipient_id)
        if recipient is None:
            raise ResourceNotFoundError("notification_email")
        return recipient

    def update_email(self, recipient_id: int, data: dict[str, object]) -> NotificationEmail:
        existing = self.get_email(recipient_id)
        email_value = data.get("email", existing.email)
        email = existing.email if email_value is None else str(email_value)
        duplicate = self.recipients.get_by_email(email)
        if duplicate and duplicate.id != recipient_id:
            raise DuplicateResourceError("email_already_exists", "A notification email with this address already exists.")
        return self.recipients.update(recipient_id, data)

    def delete_email(self, recipient_id: int) -> None:
        self.get_email(recipient_id)
        self.recipients.delete(recipient_id)


class TelegramChatService:
    def __init__(self, chats: TelegramChatRepository):
        self.chats = chats

    def create_chat(self, chat_id: str, description: str | None, active: bool) -> TelegramChat:
        if self.chats.get_by_chat_id(chat_id):
            raise DuplicateResourceError("telegram_chat_already_exists", "A Telegram chat with this chat ID already exists.")
        return self.chats.create(chat_id, description, active)

    def list_chats(self) -> list[TelegramChat]:
        return self.chats.list()

    def get_chat(self, recipient_id: int) -> TelegramChat:
        recipient = self.chats.get_by_id(recipient_id)
        if recipient is None:
            raise ResourceNotFoundError("notification_telegram_chat")
        return recipient

    def update_chat(self, recipient_id: int, data: dict[str, object]) -> TelegramChat:
        existing = self.get_chat(recipient_id)
        chat_id_value = data.get("chat_id", existing.chat_id)
        chat_id = existing.chat_id if chat_id_value is None else str(chat_id_value)
        duplicate = self.chats.get_by_chat_id(chat_id)
        if duplicate and duplicate.id != recipient_id:
            raise DuplicateResourceError("telegram_chat_already_exists", "A Telegram chat with this chat ID already exists.")
        return self.chats.update(recipient_id, data)

    def delete_chat(self, recipient_id: int) -> None:
        self.get_chat(recipient_id)
        self.chats.delete(recipient_id)
