from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.config.settings import Settings

logger = logging.getLogger(__name__)


class SMTPNotifier:
    def __init__(self, settings: Settings):
        self.settings = settings

    def send(self, recipients: list[str], subject: str, message: str) -> None:
        if not self.settings.smtp_enabled:
            return
        if not recipients:
            return
        if not self.settings.smtp_host or not self.settings.smtp_from_email:
            logger.warning("SMTP notifications are enabled but SMTP_HOST or SMTP_FROM_EMAIL is missing")
            return
        email = EmailMessage()
        email["Subject"] = subject
        email["From"] = self.settings.smtp_from_email
        email["To"] = ", ".join(recipients)
        email.set_content(message)
        with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=20) as smtp:
            if self.settings.smtp_use_tls:
                smtp.starttls(context=ssl.create_default_context())
            password = self.settings.smtp_password.get_secret_value()
            if self.settings.smtp_username and password:
                smtp.login(self.settings.smtp_username, password)
            smtp.send_message(email)
        logger.info("SMTP notification sent to %s recipient(s)", len(recipients))
