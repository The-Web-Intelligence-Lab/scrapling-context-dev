"""Errors raised by scrapling-context-dev. They are not empty pages."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


class ContextDevError(Exception):
    """Base error for the Context.dev integration."""


class ContextDevConfigurationError(ContextDevError):
    """Raised when local settings are invalid."""


class ContextDevUnsupportedRequestError(ContextDevError):
    """Raised when a request cannot be represented honestly by /v1/web/scrape."""


class ContextDevAPIError(ContextDevError):
    """Raised when Context.dev returns an HTTP 4xx or 5xx.

    A quota failure such as ``KEYLESS_LIMIT_REACHED`` uses this type. Callers
    must not report it as a successful page with zero matches.
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int,
        error_code: str | None = None,
        request_id: str | None = None,
        signup_url: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.request_id = request_id
        self.signup_url = signup_url


class ContextDevTargetError(ContextDevError):
    """Raised when Context.dev returns HTTP 200 but the target page did not render."""

    def __init__(
        self,
        message: str,
        *,
        url: str,
        error_code: str | None = None,
        request_id: str | None = None,
    ) -> None:
        super().__init__(message)
        self.url = url
        self.error_code = error_code
        self.request_id = request_id


def error_from_payload(status_code: int, body: Mapping[str, Any] | None) -> ContextDevAPIError:
    payload = body or {}
    error_code = payload.get("error_code")
    request_id = payload.get("request_id")
    signup_url = payload.get("signup_url")
    raw_message = payload.get("message")
    message = (
        raw_message
        if isinstance(raw_message, str)
        else f"Context.dev API error (HTTP {status_code}, error_code={error_code})"
    )
    if isinstance(error_code, str) and error_code not in message:
        message = f"{error_code}: {message}"
    return ContextDevAPIError(
        message,
        status_code=status_code,
        error_code=error_code if isinstance(error_code, str) else None,
        request_id=request_id if isinstance(request_id, str) else None,
        signup_url=signup_url if isinstance(signup_url, str) else None,
    )
