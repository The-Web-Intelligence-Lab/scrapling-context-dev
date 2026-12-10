"""Scrapling session backed by Context.dev.

``SessionManager`` calls ``await session.fetch(url, **kwargs)`` for any session
that is not a built-in ``FetcherSession``. This object matches that contract:
``__aenter__``, ``__aexit__``, ``_is_alive``, and ``fetch``.
"""

from __future__ import annotations

from typing import Any

from scrapling.engines.toolbelt.custom import Response

from .client import AsyncContextScraper, AuthMode, ScrapeResult
from .errors import ContextDevUnsupportedRequestError

_REFUSED_KWARGS = frozenset(
    {
        "headers",
        "extra_headers",
        "cookies",
        "proxy",
        "proxies",
        "data",
        "json",
        "body",
        "impersonate",
        "stealth",
        "stealthy_headers",
        "auth",
    }
)


class AsyncContextSession:
    """Async Scrapling session. Register it with ``SessionManager.add``."""

    def __init__(
        self,
        *,
        auth_mode: AuthMode = "auto",
        api_key: str | None = None,
        base_url: str = "https://api.context.dev/v1",
        timeout: float = 120.0,
        include_markdown: bool = False,
        block_private_urls: bool = True,
    ) -> None:
        self._include_markdown = include_markdown
        self._is_alive = False
        self._scraper = AsyncContextScraper(
            auth_mode=auth_mode,
            api_key=api_key,
            base_url=base_url,
            timeout=timeout,
            block_private_urls=block_private_urls,
            user_agent="scrapling-context-dev/0.1.2",
        )

    @property
    def effective_auth_mode(self) -> str:
        return self._scraper.effective_auth_mode

    async def __aenter__(self) -> AsyncContextSession:
        self._is_alive = True
        return self

    async def __aexit__(self, *_exc: object) -> None:
        self._is_alive = False
        await self._scraper.aclose()

    async def fetch(self, url: str, **kwargs: Any) -> Response:
        """Render ``url`` and return a Scrapling ``Response``.

        Scrapy-style request headers, cookies, and proxy settings are refused.
        They are not forwarded to Context.dev and they are not applied locally.
        """
        method = str(kwargs.pop("method", "GET")).upper()
        if method != "GET":
            raise ContextDevUnsupportedRequestError(
                f"HTTP method {method!r} is not supported. Context.dev /v1/web/scrape renders a GET."
            )
        refused = sorted(name for name in _REFUSED_KWARGS if kwargs.get(name))
        if refused:
            raise ContextDevUnsupportedRequestError(
                "Refusing request options that Context.dev would not apply to the target: "
                + ", ".join(refused)
            )
        include_markdown = bool(kwargs.pop("include_markdown", self._include_markdown))
        kwargs.pop("timeout", None)
        if kwargs:
            raise ContextDevUnsupportedRequestError(
                "Unsupported fetch options: " + ", ".join(sorted(str(name) for name in kwargs))
            )
        result = await self._scraper.scrape(url, include_markdown=include_markdown)
        return response_from_scrape(result)

    async def aclose(self) -> None:
        await self.__aexit__(None, None, None)


def response_from_scrape(result: ScrapeResult) -> Response:
    headers = {
        "content-type": "text/html; charset=utf-8",
        "x-context-dev-status-is-synthetic": "true",
    }
    if result.request_id:
        headers["x-context-dev-request-id"] = result.request_id
    return Response(
        url=result.final_url,
        content=result.html,
        status=200,
        reason="OK",
        cookies={},
        headers=headers,
        request_headers={},
        encoding="utf-8",
        meta={
            "context_dev": {
                "request_id": result.request_id,
                "auth_mode": result.auth_mode,
                "markdown": result.markdown,
                "credits_consumed": result.credits_consumed,
                "status_is_synthetic": True,
                "target_status_code": None,
            }
        },
    )
