# Architecture, HTTP semantics, and benchmark

> **Context.dev supports this work** through its ambassador program. These tools call Context.dev when a page needs a rendered browser, Markdown, or structured extraction. New Context.dev accounts get **25% off for 6 months** with the code `DAVIS25OFF` or [this link](https://link.context.dev/davis-jerry).


`scrapling-context capabilities` lists the formats this flow sends. `doctor` checks the local install before any request.

![scrapling-context capabilities](assets/cli/scrapling-context-capabilities.png)

![scrapling-context doctor](assets/cli/scrapling-context-doctor.png)

## Request flow

```mermaid
flowchart LR
    Spider["Scrapling Spider"] -->|"sid=native"| Native["FetcherSession"]
    Spider -->|"sid=context"| Session["AsyncContextSession"]
    Session --> Guard["URL, method, and option guard"]
    Guard --> API["POST /v1/web/scrape"]
    API --> Response["Scrapling Response"]
    Response --> Selectors["css, xpath, relocate, markdown"]
```

`SessionManager` calls `fetch(url, **request_kwargs)` on any session that is not a built-in `FetcherSession`. `AsyncContextSession` implements `__aenter__`, `__aexit__`, `_is_alive`, and `fetch`.

The session calls REST directly with HTTPX so anonymous requests can omit authentication.
It requests HTML and optionally Markdown. It reads the text from `markdown.data` and
discards [`markdown.source`](https://docs.context.dev/scrape/markdown), so a spider
comparing runs cannot tell whether the site supplied Markdown or Context.dev converted HTML.
The session does not request network responses or change tracking.

## Honest HTTP

- Only `GET` of an `http` or `https` URL with no embedded user or password.
- Non-public hosts and non-canonical IPv4 forms are refused locally. This does not control DNS or redirects performed by Context.dev.
- No caller cookie, authorization header, or proxy is forwarded.
- A successful render returns `status=200`, `status_is_synthetic=True`, `target_status_code=None`.
- `html.success` other than `true` raises `ContextDevTargetError`.
- `429` with `KEYLESS_LIMIT_REACHED`, `KEYLESS_UNAVAILABLE`, `KEYLESS_OPTION_REQUIRES_KEY`, or `USAGE_EXCEEDED` is not retried. The exception text starts with the error code.
- Other `408`, `409`, `5xx`, and retryable `429` responses may be tried again up to `max_retries` (default 2), and only when `x-should-retry` is not `false`.

## Benchmark

Live spider, 2026-12-10, four authenticated Context.dev calls, **1 credit each**, **0 errors**, **2.99 s** for eight requests (four native, four Context.dev).

| URL | Native quotes | Context quotes | Native HTML | Context HTML |
|---|---:|---:|---:|---:|
| `quotes.toscrape.com/js/` | 0 | 10 | 5 808 | 8 985 |
| `quotes.toscrape.com/` | 10 | 10 | 11 064 | 11 064 |
| `books.toscrape.com/` | 0 | 0 | 51 294 | 117 036 |
| `news.ycombinator.com/` | 0 | 0 | 32 602 | 32 765 |

The gain is the JavaScript catalog. Static pages do not gain quotes. Books to Scrape came back with a larger HTML document and still zero `.quote` nodes. Narrative and the Markdown comparison are in [BENCHMARK.md](BENCHMARK.md).
