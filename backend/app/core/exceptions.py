"""Shared exceptions and HTTP error helpers."""

from typing import Any

from fastapi import HTTPException, status


class AppError(Exception):
    def __init__(self, message: str, code: str = "app_error") -> None:
        self.message = message
        self.code = code
        super().__init__(message)


class NotFoundError(AppError):
    def __init__(self, resource: str = "Resource") -> None:
        super().__init__(f"{resource} not found", code="not_found")


class ForbiddenError(AppError):
    def __init__(self, message: str = "Forbidden") -> None:
        super().__init__(message, code="forbidden")


class UnauthorizedError(AppError):
    def __init__(self, message: str = "Unauthorized") -> None:
        super().__init__(message, code="unauthorized")


class ValidationError(AppError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="validation_error")


def http_error(
    status_code: int,
    detail: str,
    *,
    headers: dict[str, Any] | None = None,
) -> HTTPException:
    return HTTPException(status_code=status_code, detail=detail, headers=headers)


def not_found(detail: str = "Not found") -> HTTPException:
    return http_error(status.HTTP_404_NOT_FOUND, detail)


def forbidden(detail: str = "Forbidden") -> HTTPException:
    return http_error(status.HTTP_403_FORBIDDEN, detail)


def unauthorized(detail: str = "Could not validate credentials") -> HTTPException:
    return http_error(
        status.HTTP_401_UNAUTHORIZED,
        detail,
        headers={"WWW-Authenticate": "Bearer"},
    )
