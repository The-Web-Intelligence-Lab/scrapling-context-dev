"""Spider that fetches the same URL natively and through Context.dev.

Native Scrapy-style HTTP (``FetcherSession``) does not run JavaScript.
``AsyncContextSession`` returns the rendered DOM to the same ``parse`` selectors.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

from scrapling.fetchers import FetcherSession
from scrapling.spiders import Request, Spider

from scrapling_context_dev import AsyncContextSession, ContextDevAPIError


class NativeAndContextSpider(Spider):
    name = "native_and_context"
    logging_level = 30

    def __init__(self, urls: list[str], *, auth_mode: str = "auto", api_key: str | None = None) -> None:
        self._urls = urls
        self._auth_mode = auth_mode
        self._api_key = api_key
        self.rows: list[dict[str, Any]] = []
        self.errors: list[dict[str, Any]] = []
        super().__init__()

    def configure_sessions(self, manager: Any) -> None:
        manager.add("native", FetcherSession())
        manager.add(
            "context",
            AsyncContextSession(
                auth_mode=self._auth_mode,  # type: ignore[arg-type]
                api_key=self._api_key,
                include_markdown=True,
            ),
        )

    async def start_requests(self) -> AsyncGenerator[Request, None]:
        for url in self._urls:
            yield Request(url, sid="native", callback=self.parse_native)
            yield Request(url, sid="context", callback=self.parse_context, include_markdown=True)

    async def parse(self, response: Any) -> AsyncGenerator[dict[str, Any], None]:
        row = _row("default", response, context_markdown=None)
        self.rows.append(row)
        yield row

    async def parse_native(self, response: Any) -> AsyncGenerator[dict[str, Any], None]:
        row = _row("native", response, context_markdown=None)
        self.rows.append(row)
        yield row

    async def parse_context(self, response: Any) -> AsyncGenerator[dict[str, Any], None]:
        meta = response.meta.get("context_dev") or {}
        row = _row("context", response, context_markdown=meta.get("markdown"))
        row["credits_consumed"] = meta.get("credits_consumed")
        row["request_id"] = meta.get("request_id")
        row["status_is_synthetic"] = meta.get("status_is_synthetic")
        self.rows.append(row)
        yield row

    async def on_error(self, request: Request, error: Exception) -> None:
        code = getattr(error, "error_code", None)
        self.errors.append(
            {
                "url": request.url,
                "sid": request.sid,
                "type": type(error).__name__,
                "error_code": code,
                "message": str(error),
            }
        )
        if isinstance(error, ContextDevAPIError) and code == "KEYLESS_LIMIT_REACHED":
            self.logger.error("KEYLESS_LIMIT_REACHED for %s. Not an empty catalog.", request.url)


def _row(kind: str, response: Any, *, context_markdown: str | None) -> dict[str, Any]:
    quotes = response.css(".quote .text::text").getall()
    local_markdown = _local_markdown(response)
    relocated = 0
    if quotes:
        first = response.css(".quote").first
        if first is not None:
            relocated = len(response.relocate(first, percentage=40))
    return {
        "kind": kind,
        "url": response.url,
        "status": response.status,
        "quotes": len(quotes),
        "html_chars": len(response.body),
        "context_markdown_chars": len(context_markdown or ""),
        "scrapling_markdown_chars": len(local_markdown or ""),
        "scrapling_markdown_error": None if local_markdown is not None else "markdownify-missing",
        "relocate_matches": relocated,
    }


def _local_markdown(response: Any) -> str | None:
    try:
        return response.markdown(main_content_only=True)
    except Exception:
        return None
