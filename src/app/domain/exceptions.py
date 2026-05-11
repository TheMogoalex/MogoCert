from __future__ import annotations

class MogoCertError(Exception):
    def __init__(self, error: str, message: str, status_code: int = 400):
        self.error = error
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class ResourceNotFoundError(MogoCertError):
    def __init__(self, resource: str):
        super().__init__(f"{resource}_not_found", f"The requested {resource} was not found.", 404)


class DuplicateResourceError(MogoCertError):
    def __init__(self, error: str, message: str):
        super().__init__(error, message, 409)


class InvalidOperationError(MogoCertError):
    def __init__(self, error: str, message: str):
        super().__init__(error, message, 400)
