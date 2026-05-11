#!/usr/bin/env sh
set -eu
cd /app
export PYTHONPATH=/app/src
python -m app.infrastructure.scheduler.daily_check
