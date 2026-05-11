from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))


@pytest.fixture()
def auth_headers() -> dict[str, str]:
    return {"Authorization": "Bearer test-token"}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("API_BEARER_TOKEN", "test-token")
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "mogocert-test.sqlite3"))
    monkeypatch.setenv("SMTP_ENABLED", "false")
    monkeypatch.setenv("TELEGRAM_ENABLED", "false")
    monkeypatch.setenv("LOG_FILE", str(tmp_path / "app.log"))
    from app.config.settings import get_settings
    from app.infrastructure.db.database import reset_database_state
    get_settings.cache_clear()
    reset_database_state()
    import main
    importlib.reload(main)
    with TestClient(main.app) as test_client:
        yield test_client
    main.app.dependency_overrides.clear()
    reset_database_state()
    get_settings.cache_clear()
