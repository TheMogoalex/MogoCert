#!/usr/bin/env sh
set -eu
mkdir -p "$(dirname "${DATABASE_PATH:-/data/mogocert.sqlite3}")"
mkdir -p "$(dirname "${LOG_FILE:-/data/logs/app.log}")"
/app/scripts/run-cron.sh
exec uvicorn main:app --host 0.0.0.0 --port 8000
