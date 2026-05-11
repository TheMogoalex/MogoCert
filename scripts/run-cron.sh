#!/usr/bin/env sh
set -eu
python - <<'PY'
import os
import shlex
keys = [
    "API_BEARER_TOKEN",
    "DATABASE_PATH",
    "CERT_EXPIRY_THRESHOLD_DAYS",
    "SMTP_ENABLED",
    "SMTP_HOST",
    "SMTP_PORT",
    "SMTP_USERNAME",
    "SMTP_PASSWORD",
    "SMTP_FROM_EMAIL",
    "SMTP_USE_TLS",
    "TELEGRAM_ENABLED",
    "TELEGRAM_BOT_TOKEN",
    "LOG_LEVEL",
    "LOG_FILE",
    "LOG_MAX_BYTES",
    "LOG_BACKUP_COUNT",
    "APP_NAME",
    "APP_VERSION",
    "PYTHONPATH",
    "TZ",
]
with open("/app/.container-env", "w", encoding="utf-8") as file:
    for key in keys:
        if key in os.environ:
            file.write(f"export {key}={shlex.quote(os.environ[key])}\n")
os.chmod("/app/.container-env", 0o600)
PY
cron
