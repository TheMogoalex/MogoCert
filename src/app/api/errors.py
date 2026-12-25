from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.domain.exceptions import MogoCertError


def _clean_validation_errors(errors: list[dict[str, object]]) -> list[dict[str, object]]:
    # "ctx" and "input" may hold values that JSON cannot represent, such as exceptions or NaN.
    return [{key: value for key, value in error.items() if key not in {"ctx", "input"}} for error in errors]


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(MogoCertError)
    async def handle_mogocert_error(request: Request, exc: MogoCertError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"error": exc.error, "message": exc.message})

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"error": "validation_error", "message": "Invalid request data.", "details": _clean_validation_errors(exc.errors())})

    # Starlette's class also covers the errors raised by the router, such as unknown paths.
    @app.exception_handler(HTTPException)
    async def handle_http_error(request: Request, exc: HTTPException) -> JSONResponse:
        if isinstance(exc.detail, dict) and "error" in exc.detail and "message" in exc.detail:
            return JSONResponse(status_code=exc.status_code, content=exc.detail, headers=exc.headers)
        return JSONResponse(status_code=exc.status_code, content={"error": "http_error", "message": str(exc.detail)}, headers=exc.headers)
