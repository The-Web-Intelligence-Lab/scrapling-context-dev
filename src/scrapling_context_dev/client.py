"""Async client for Context.dev ``POST /v1/web/scrape``.

Anonymous calls send no ``Authorization`` header. ``KEYLESS_LIMIT_REACHED`` is
not retried and is raised as ``ContextDevAPIError``.
"""

from __future__ import annotations

import ipaddress
import os
import socket
from collections.abc import Mapping
from typing import Any, Literal
from urllib.parse import urlsplit

import httpx

from .errors import (
    ContextDevConfigurationError,
    ContextDevError,
    ContextDevTargetError,
    ContextDevUnsupportedRequestError,
    error_from_payload,
)

AuthMode = Literal["anonymous", "api_key", "auto"]
DEFAULT_BASE_URL = "https://api.context.dev/v1"
DEFAULT_TIMEOUT = 120.0
_BLOCKED_HOSTNAMES = frozenset({"localhost", "localhost.localdomain"})
_NO_RETRY_CODES = frozenset(
    {"KEYLESS_LIMIT_REACHED", "KEYLESS_UNAVAILABLE", "KEYLESS_OPTION_REQUIRES_KEY", "USAGE_EXCEEDED"}
)


def validate_service_url(url: str, *, label: str = "service URL") -> str:
    cleaned = url.strip()
    parsed = urlsplit(cleaned)
    if parsed.username is not None or parsed.password is not None:
        raise ContextDevConfigurationError(f"{label} must not contain embedded credentials.")
    host = (parsed.hostname or "").lower().rstrip(".")
    if parsed.scheme == "https" and host:
        return cleaned
    if parsed.scheme == "http" and host in ("127.0.0.1", "::1", "localhost"):
        return cleaned
    raise ContextDevConfigurationError(f"Insecure or invalid {label} {url!r}: HTTPS is required.")


def validate_target_url(url: str, *, block_private_urls: bool = True) -> None:
    """Reject schemes, embedded secrets, and non-public targets before the request leaves the machine."""
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https"):
        raise ContextDevUnsupportedRequestError(
            f"Unsupported URL scheme {parsed.scheme!r}; only 'http' and 'https' are supported."
        )
    if not parsed.hostname:
        raise ContextDevUnsupportedRequestError("Target URL must include a valid hostname.")
    if parsed.username is not None or parsed.password is not None:
        raise ContextDevUnsupportedRequestError(
            "URLs containing embedded credentials (user:pass@host) are rejected."
        )
    if not block_private_urls:
        return

    host = parsed.hostname.lower().rstrip(".")
    if host in _BLOCKED_HOSTNAMES or host.endswith(".localhost") or host.endswith(".local"):
        raise ContextDevUnsupportedRequestError(
            f"Refusing to send local/private hostname {host!r} to Context.dev."
        )
    ip: ipaddress.IPv4Address | ipaddress.IPv6Address | None = None
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        try:
            ip = ipaddress.IPv4Address(socket.inet_aton(host))
        except OSError:
            return
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
        raise ContextDevUnsupportedRequestError(f"Refusing to send non-public IP address {host!r} to Context.dev.")


class ScrapeResult:
    """Successful render. ``status_is_synthetic`` is always true: Context.dev does not return the target status."""

    def __init__(
        self,
        *,
        html: str,
        final_url: str,
        request_id: str | None,
        markdown: str | None,
        auth_mode: str,
    ) -> None:
        self.html = html
        self.final_url = final_url
        self.request_id = request_id
        self.markdown = markdown
        self.auth_mode = auth_mode
        self.credits_consumed: int | None = None
        self.status_is_synthetic = True


class AsyncContextScraper:
    def __init__(
        self,
        *,
        auth_mode: AuthMode = "auto",
        api_key: str | None = None,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = 2,
        block_private_urls: bool = True,
        user_agent: str = "scrapling-context-dev/0.1.2",
        keyring_service: str = "scrapling-context-dev",
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        if auth_mode not in ("anonymous", "api_key", "auto"):
            raise ContextDevConfigurationError(f"Unsupported auth_mode {auth_mode!r}.")
        self.base_url = validate_service_url(base_url, label="base_url").rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.block_private_urls = block_private_urls
        self.user_agent = user_agent
        self.keyring_service = keyring_service
        self._owns_client = http_client is None
        self._client = http_client or httpx.AsyncClient(
            timeout=httpx.Timeout(timeout, connect=15.0),
            follow_redirects=False,
        )
        self._api_key, self.effective_auth_mode = _resolve_auth(
            auth_mode, api_key, keyring_service=keyring_service
        )

    async def scrape(self, url: str, *, include_markdown: bool = False) -> ScrapeResult:
        validate_target_url(url, block_private_urls=self.block_private_urls)
        payload: dict[str, Any] = {"url": url, "formats": {"html": True, "markdown": include_markdown}}
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": self.user_agent,
        }
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"

        attempt = 0
        while True:
            try:
                response = await self._client.post(f"{self.base_url}/web/scrape", json=payload, headers=headers)
            except (httpx.TimeoutException, httpx.NetworkError):
                if attempt < self.max_retries:
                    attempt += 1
                    continue
                raise
            if response.status_code < 400:
                break
            if attempt < self.max_retries and _should_retry(response):
                attempt += 1
                continue
            body = _json_object(response)
            raise error_from_payload(response.status_code, body)

        data = _json_object(response)
        if data is None:
            raise ContextDevError("Unexpected non-object JSON response from Context.dev.")
        html_obj = data.get("html")
        if not isinstance(html_obj, Mapping) or html_obj.get("success") is not True:
            err_code = html_obj.get("error_code") if isinstance(html_obj, Mapping) else None
            raw_msg = html_obj.get("message") if isinstance(html_obj, Mapping) else None
            raise ContextDevTargetError(
                raw_msg if isinstance(raw_msg, str) else "Context.dev failed to render HTML for the target URL.",
                url=str(data.get("url") or url),
                error_code=str(err_code) if err_code is not None else None,
                request_id=str(data.get("request_id") or "") or None,
            )
        raw_html = html_obj.get("data")
        if not isinstance(raw_html, str):
            raise ContextDevTargetError(
                "Context.dev returned empty HTML data.",
                url=str(data.get("url") or url),
                request_id=str(data.get("request_id") or "") or None,
            )
        markdown = _markdown(data.get("markdown")) if include_markdown else None
        request_id = data.get("request_id")
        result = ScrapeResult(
            html=raw_html,
            final_url=str(data.get("url") or url),
            request_id=request_id if isinstance(request_id, str) and request_id else None,
            markdown=markdown,
            auth_mode=self.effective_auth_mode,
        )
        result.credits_consumed = _credits_consumed(data.get("key_metadata"))
        return result

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()


def read_stored_api_key(service: str) -> tuple[str | None, str | None]:
    """Return ``(key, error_name)``. The key is never logged by callers.

    ``error_name`` is set when keyring exists but the OS store refuses access.
    A missing keyring package is ``(None, None)``.
    """
    try:
        import keyring
    except ImportError:
        return None, None
    try:
        value = keyring.get_password(service, "api_key")
    except Exception as exc:
        return None, type(exc).__name__
    if isinstance(value, str) and value.strip():
        return value.strip(), None
    return None, None


def _resolve_auth(
    auth_mode: AuthMode,
    api_key: str | None,
    *,
    keyring_service: str,
) -> tuple[str | None, str]:
    if auth_mode == "anonymous":
        if api_key:
            raise ContextDevConfigurationError("api_key cannot be set when auth_mode='anonymous'.")
        return None, "anonymous"
    candidate = api_key if api_key is not None else os.environ.get("CONTEXT_DEV_API_KEY")
    cleaned = candidate.strip() if isinstance(candidate, str) else ""
    if not cleaned:
        stored, _error = read_stored_api_key(keyring_service)
        cleaned = stored or ""
    if auth_mode == "api_key":
        if not cleaned:
            raise ContextDevConfigurationError(
                "auth_mode='api_key' requires api_key, CONTEXT_DEV_API_KEY, "
                "or a key stored with the auth set-key command."
            )
        return cleaned, "api_key"
    if cleaned:
        return cleaned, "api_key"
    return None, "anonymous"


def _should_retry(response: httpx.Response) -> bool:
    header = response.headers.get("x-should-retry")
    if header == "false":
        return False
    if header == "true":
        return True
    if response.status_code in (408, 409) or response.status_code >= 500:
        return True
    if response.status_code != 429:
        return False
    body = _json_object(response)
    code = body.get("error_code") if isinstance(body, Mapping) else None
    if code in _NO_RETRY_CODES:
        return False
    return True


def _json_object(response: httpx.Response) -> Mapping[str, Any] | None:
    try:
        body: Any = response.json()
    except Exception:
        return None
    return body if isinstance(body, Mapping) else None


def _credits_consumed(value: Any) -> int | None:
    if isinstance(value, Mapping) and isinstance(value.get("credits_consumed"), int):
        return value["credits_consumed"]
    return None


def _markdown(value: Any) -> str | None:
    if isinstance(value, Mapping) and value.get("success") is True and isinstance(value.get("data"), str):
        return value["data"]
    return None


__all__ = [
    "DEFAULT_BASE_URL",
    "AsyncContextScraper",
    "AuthMode",
    "ScrapeResult",
    "validate_target_url",
]
