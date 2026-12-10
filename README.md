# scrapling-context-dev

Independent [Scrapling](https://github.com/D4Vinci/Scrapling) session for [Context.dev](https://context.dev). It is not maintained by Scrapling or Context.dev. Built by [The Web Intelligence Lab](https://github.com/The-Web-Intelligence-Lab).

Context.dev renders the page. Scrapling parses it (`.css()`, `.xpath()`, adaptive parsing). This package does not send a pull request to Scrapling core. Development of this package used AI assistance.

## Install

```bash
pip install scrapling-context-dev
```

## Use with SessionManager

```python
import asyncio
from scrapling.spiders import Request, SessionManager
from scrapling_context_dev import AsyncContextSession

async def main() -> None:
    manager = SessionManager()
    manager.add("context", AsyncContextSession(auth_mode="anonymous"), default=True)
    async with manager:
        page = await manager.fetch(Request("https://quotes.toscrape.com/js/"))
        print(page.css(".quote .text::text").getall())

asyncio.run(main())
```

`auth_mode="auto"` uses `CONTEXT_DEV_API_KEY` when it is set, and stays anonymous otherwise. Anonymous mode never reads that variable.

## Empty page and quota

A rendered page with zero selector matches is a successful `Response`. `429 KEYLESS_LIMIT_REACHED` raises `ContextDevAPIError` and is not that empty result. The CLI exits `1` and does not print a zero count.

Target headers, cookies, and proxies passed to `fetch` are rejected. They are not forwarded to Context.dev. `Response.status` is a synthetic `200` after a successful render. The target HTTP status is not available (`meta["context_dev"]["target_status_code"] is None`).

`Spider.start()` is synchronous. Do not call it from inside a running event loop.

Live measurements for the JavaScript quotes page, the static quotes page, Books to Scrape, and Hacker News are in [docs/BENCHMARK.md](docs/BENCHMARK.md). On `/js/`, native HTTP found 0 quotes and Context.dev found 10.

## CLI

```bash
scrapling-context scrape https://example.com --mode anonymous
```
