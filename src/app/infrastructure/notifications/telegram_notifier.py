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
        for chat_id in chat_ids:
            self._send_one(token, chat_id, message)
        logger.info("Telegram notification sent to %s chat(s)", len(chat_ids))

    def _send_one(self, token: str, chat_id: str, message: str) -> None:
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        payload = urllib.parse.urlencode({"chat_id": chat_id, "text": message}).encode("utf-8")
        request = urllib.request.Request(url, data=payload, method="POST")
        with urllib.request.urlopen(request, timeout=20) as response:
            response.read()
