from __future__ import annotations

import secrets

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config.settings import Settings, get_settings

security_scheme = HTTPBearer(auto_error=False)


def require_bearer_token(credentials: HTTPAuthorizationCredentials | None = Security(security_scheme), settings: Settings = Depends(get_settings)) -> None:
    expected_token = settings.api_bearer_token.get_secret_value()
    provided_token = credentials.credentials if credentials else ""
    if not expected_token or not credentials or credentials.scheme.lower() != "bearer" or not secrets.compare_digest(provided_token, expected_token):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": "unauthorized", "message": "A valid Bearer token is required."}, headers={"WWW-Authenticate": "Bearer"})
