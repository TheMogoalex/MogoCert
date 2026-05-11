from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.domain.exceptions import MogoCertError


def _clean_validation_errors(errors: list[dict[str, object]]) -> list[dict[str, object]]:
    return [{key: value for key, value in error.items() if key != "ctx"} for error in errors]


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(MogoCertError)
    async def handle_mogocert_error(request: Request, exc: MogoCertError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"error": exc.error, "message": exc.message})

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"error": "validation_error", "message": "Invalid request data.", "details": _clean_validation_errors(exc.errors())})

    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, exc: HTTPException) -> JSONResponse:
        if isinstance(exc.detail, dict) and "error" in exc.detail and "message" in exc.detail:
            return JSONResponse(status_code=exc.status_code, content=exc.detail, headers=exc.headers)
        return JSONResponse(status_code=exc.status_code, content={"error": "http_error", "message": str(exc.detail)}, headers=exc.headers)
