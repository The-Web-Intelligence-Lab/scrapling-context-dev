# Host-pipeline benchmark — 2026-12-10

> **Context.dev supports this work** through its ambassador program. These tools call Context.dev when a page needs a rendered browser, Markdown, or structured extraction. New Context.dev accounts get **25% off for 6 months** with the code `DAVIS25OFF` or [this link](https://link.context.dev/davis-jerry).


Measured with Scrapling `0.5.3` and `scrapling-context-dev` `0.1.1`. The spider in `examples/compare_spider.py` fetches each URL twice: `FetcherSession` (native HTTP, no JavaScript) and `AsyncContextSession` (Context.dev). Authenticated calls. Each Context.dev request billed **1 credit**. Four requests, four credits.

`Response.status` on the Context.dev path is a synthetic `200`. `relocate_matches` is Scrapling's adaptive search for elements similar to the first `.quote` on that same response.

| URL | Native quotes | Context quotes | Native HTML | Context HTML | Context Markdown | Scrapling `markdown()` | `relocate` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `quotes.toscrape.com/js/` | **0** | **10** | 5 808 | 8 985 | 1 684 | 1 621 | 10 |
| `quotes.toscrape.com/` | 10 | 10 | 11 064 | 11 064 | 4 395 | 3 001 | 10 |
| `books.toscrape.com/` | 0 | 0 | 51 294 | 117 036 | 11 601 | 10 489 | 0 |
| `news.ycombinator.com/` | 0 | 0 | 32 602 | 32 765 | 13 244 | 9 594 | 0 |

## What the numbers say

The JavaScript shell at `/js/` is the gain. Native HTTP returns the empty shell (0 quotes, 190 characters of Scrapling Markdown). Context.dev returns the rendered catalog (10 quotes). Adaptive `relocate` then finds the other nine quote nodes from the first one.

On the static quotes page both paths find 10 quotes and the same HTML size. Context.dev Markdown is longer than Scrapling's `response.markdown()` because the cleaners differ. Both are usable. Prefer Scrapling's converter when you already depend on `scrapling[rag]`. Prefer Context.dev Markdown when you want the provider's article extraction.

Hacker News is already server-rendered. The two HTML sizes match. Context.dev does not add quotes that are not there. Books to Scrape also has no `.quote` nodes. Context.dev returned a larger HTML document (117 036 vs 51 294 bytes) without creating catalog rows the quote selector could see. A zero quote count there is a real empty match for that selector, not a quota failure.

The spider run reported **0 errors** and finished in **2.99 s** for all eight requests.

## Problems found and fixed

- Scrapling's spider API imports the `fetchers` extra (`curl_cffi`, `patchright`, `playwright-blocker`). Depending on bare `scrapling` installs the parser only, and `SessionManager` cannot be imported. The package now depends on `scrapling[fetchers,rag]`.
- `Spider.start()` uses `anyio.run`. Call it from synchronous code. Calling it inside a running event loop raises `RuntimeError`.
- `KEYLESS_LIMIT_REACHED` is included in the exception string, so a host that only stores `str(error)` still shows the code.
