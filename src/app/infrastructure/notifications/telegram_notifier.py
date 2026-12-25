from __future__ import annotations

import logging
import urllib.parse
import urllib.request

from app.config.settings import Settings

logger = logging.getLogger(__name__)


class TelegramNotifier:
    def __init__(self, settings: Settings):
        self.settings = settings

    def send(self, chat_ids: list[str], message: str) -> None:
        if not self.settings.telegram_enabled:
            return
        if not chat_ids:
            return
        token = self.settings.telegram_bot_token.get_secret_value()
        if not token:
            logger.warning("Telegram notifications are enabled but TELEGRAM_BOT_TOKEN is missing")
            return
        sent = 0
        for chat_id in chat_ids:
            try:
                self._send_one(token, chat_id, message)
                sent += 1
            except Exception as exc:
                # Other exception types may include the request URL, which contains the bot token.
                reason = str(exc) if isinstance(exc, OSError) else type(exc).__name__
                logger.error("Telegram notification failed for chat_id=%s: %s", chat_id, reason)
        logger.info("Telegram notification sent to %s of %s chat(s)", sent, len(chat_ids))

    def _send_one(self, token: str, chat_id: str, message: str) -> None:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = urllib.parse.urlencode({"chat_id": chat_id, "text": message}).encode("utf-8")
        request = urllib.request.Request(url, data=payload, method="POST")
        with urllib.request.urlopen(request, timeout=20) as response:
            response.read()
