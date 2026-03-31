"""Generic API response envelope used by all endpoints."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    """Standard API response wrapper ensuring a consistent envelope format."""

    success: bool
    data: T | None = None
    error: str | None = None


def success_response(data: T) -> ApiResponse[T]:
    """Convenience constructor for a successful API response."""
    return ApiResponse(success=True, data=data)


def error_response(msg: str) -> ApiResponse[None]:
    """Convenience constructor for an error API response."""
    return ApiResponse(success=False, error=msg)
