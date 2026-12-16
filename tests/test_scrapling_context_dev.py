from __future__ import annotations

import httpx
import pytest
import respx
from scrapling.spiders import Request, SessionManager

from scrapling_context_dev import ContextDevAPIError, ContextDevTargetError
from scrapling_context_dev.client import AsyncContextScraper
from scrapling_context_dev.errors import ContextDevUnsupportedRequestError
from scrapling_context_dev.session import AsyncContextSession

SCRAPE_URL = "https://api.context.dev/v1/web/scrape"
EMPTY_PAGE = "<html><head><title>Empty catalog</title></head><body><div class='quotes'></div></body></html>"
QUOTES_PAGE = (
    "<html><head><title>Quotes</title></head><body>"
    "<div class='quote'><span class='text'>One</span></div>"
    "<div class='quote'><span class='text'>Two</span></div>"
    "</body></html>"
)


def _ok(url: str, html: str) -> dict[str, object]:
    return {
        "url": url,
        "request_id": "req-1",
        "html": {"requested": True, "success": True, "data": html},
        "markdown": {"requested": True, "success": True, "data": "# Empty"},
    }


@pytest.mark.parametrize("source", ["markdown-direct", "html-conversion"])
@pytest.mark.asyncio
async def test_anonymous_markdown_with_source(source: str) -> None:
    url = "https://quotes.example/empty"
    body = _ok(url, EMPTY_PAGE)
    body["markdown"] = {"requested": True, "success": True, "data": "# Empty", "source": source}
    with respx.mock:
        route = respx.post(SCRAPE_URL, json={"url": url, "formats": {"html": True, "markdown": True}})
        route.respond(200, json=body)
        async with httpx.AsyncClient() as client:
            scraper = AsyncContextScraper(auth_mode="anonymous", http_client=client)
            result = await scraper.scrape(url, include_markdown=True)
    assert "authorization" not in route.calls[0].request.headers
    assert result.html == EMPTY_PAGE
    assert result.markdown == "# Empty"


@pytest.mark.asyncio
async def test_zero_matches_reach_fetch_and_quota_raises() -> None:
    session = AsyncContextSession(auth_mode="anonymous")

    def _handler(req: httpx.Request) -> httpx.Response:
        import json

        payload = json.loads(req.content)
        if str(payload["url"]).endswith("/quota"):
            return httpx.Response(
                429,
                json={
                    "error_code": "KEYLESS_LIMIT_REACHED",
                    "message": "Anonymous keyless quota reached.",
                    "request_id": "req-quota",
                    "signup_url": "https://www.context.dev/signup",
                },
            )
        return httpx.Response(200, json=_ok(payload["url"], EMPTY_PAGE))

    with respx.mock:
        route = respx.post(SCRAPE_URL).mock(side_effect=_handler)
        async with session:
            response = await session.fetch("https://quotes.example/empty")
            with pytest.raises(ContextDevAPIError) as exc_info:
                await session.fetch("https://quotes.example/quota")
    assert route.call_count == 2
    assert response.css("title::text").get() == "Empty catalog"
    assert response.css(".quote .text::text").getall() == []
    assert response.meta["context_dev"]["status_is_synthetic"] is True
    assert exc_info.value.error_code == "KEYLESS_LIMIT_REACHED"
    assert "KEYLESS_LIMIT_REACHED" in str(exc_info.value)
    assert exc_info.value.request_id == "req-quota"


@pytest.mark.asyncio
async def test_anonymous_sends_no_authorization_and_target_failure_raises() -> None:
    with respx.mock:
        route = respx.post(SCRAPE_URL).mock(
            return_value=httpx.Response(
                200,
                json={
                    "url": "https://missing.example",
                    "html": {"success": False, "error_code": "WEBSITE_NOT_FOUND", "message": "missing"},
                },
            )
        )
        scraper = AsyncContextScraper(auth_mode="anonymous", api_key=None)
        with pytest.raises(ContextDevTargetError) as exc_info:
            await scraper.scrape("https://missing.example")
        await scraper.aclose()
    assert "authorization" not in {k.lower() for k in route.calls[0].request.headers}
    assert exc_info.value.error_code == "WEBSITE_NOT_FOUND"


@pytest.mark.asyncio
async def test_private_url_and_non_get_are_refused_before_network() -> None:
    session = AsyncContextSession(auth_mode="anonymous")
    with respx.mock:
        route = respx.post(SCRAPE_URL).mock(return_value=httpx.Response(500))
        with pytest.raises(ContextDevUnsupportedRequestError):
            await session.fetch("http://127.0.0.1/secret")
        with pytest.raises(ContextDevUnsupportedRequestError):
            await session.fetch("https://example.com", method="POST")
        with pytest.raises(ContextDevUnsupportedRequestError):
            await session.fetch("https://example.com", headers={"Cookie": "a=b"})
    assert route.call_count == 0
    await session.aclose()


@pytest.mark.asyncio
async def test_rendered_quotes_are_selectable() -> None:
    session = AsyncContextSession(auth_mode="anonymous")
    with respx.mock:
        respx.post(SCRAPE_URL).mock(
            return_value=httpx.Response(200, json=_ok("https://quotes.example/js", QUOTES_PAGE))
        )
        async with session:
            response = await session.fetch("https://quotes.example/js")
    assert response.css(".quote .text::text").getall() == ["One", "Two"]


@pytest.mark.asyncio
async def test_session_manager_fetch_uses_context_session() -> None:
    manager = SessionManager()
    manager.add("context", AsyncContextSession(auth_mode="anonymous"), default=True)
    with respx.mock:
        respx.post(SCRAPE_URL).mock(
            return_value=httpx.Response(200, json=_ok("https://quotes.example/js", QUOTES_PAGE))
        )
        async with manager:
            page = await manager.fetch(Request("https://quotes.example/js", sid="context"))
    assert page.css(".quote .text::text").getall() == ["One", "Two"]
    assert page.meta["context_dev"]["status_is_synthetic"] is True
