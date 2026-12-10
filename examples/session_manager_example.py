"""Register a Context.dev session beside Scrapling's own fetchers."""

from __future__ import annotations

import asyncio

from scrapling.spiders import Request, SessionManager

from scrapling_context_dev import AsyncContextSession, ContextDevAPIError


async def main() -> None:
    manager = SessionManager()
    manager.add("context", AsyncContextSession(auth_mode="auto"), default=True)
    async with manager:
        try:
            page = await manager.fetch(Request("https://quotes.toscrape.com/js/"))
        except ContextDevAPIError as exc:
            print(f"{exc.error_code}: quota or API failure, not an empty catalog")
            return
        quotes = page.css(".quote .text::text").getall()
        print(f"quotes: {len(quotes)}")


if __name__ == "__main__":
    asyncio.run(main())
