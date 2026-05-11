from __future__ import annotations

from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.routes import router
from app.config.settings import get_settings
from app.infrastructure.db.database import init_db
from app.infrastructure.logging.setup import setup_logging


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings)
    init_db()
    application = FastAPI(title=settings.app_name, version=settings.app_version)
    register_exception_handlers(application)
    application.include_router(router)
    return application


app = create_app()
