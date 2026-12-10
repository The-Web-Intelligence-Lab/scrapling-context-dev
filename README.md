<p align="center">
  <img src="docs/assets/banner.svg" alt="scrapling-context-dev — Keyless rendering for Scrapling spiders" width="100%" />
</p>

<p align="center">
  <a href="https://github.com/The-Web-Intelligence-Lab/scrapling-context-dev/actions/workflows/ci.yml">
    <img src="https://github.com/The-Web-Intelligence-Lab/scrapling-context-dev/actions/workflows/ci.yml/badge.svg" alt="CI" />
  </a>
  <img src="https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-2563EB?logo=python&logoColor=white" alt="Python 3.11–3.13" />
  <img src="https://img.shields.io/badge/Scrapling-0.5.3%2B-0EA5E9" alt="Scrapling 0.5.3+" />
  <img src="https://img.shields.io/badge/License-Apache--2.0-0F172A" alt="License Apache-2.0" />
  <img src="https://img.shields.io/badge/Auth-Keyless%20%7C%20API%20Key-1D4ED8" alt="Keyless or API key" />
</p>

<p align="center">
  <strong>Render JavaScript pages into Scrapling responses — keep the native fetcher for static HTML, and opt in per session when the DOM is built in the browser.</strong>
</p>

<p align="center">
  <a href="#-60-second-quickstart-zero-account">Quickstart</a> ·
  <a href="docs/CLI.md">CLI</a> ·
  <a href="docs/SETTINGS.md">Session &amp; metadata</a> ·
  <a href="docs/ARCHITECTURE.md">Architecture &amp; benchmark</a> ·
  <a href="docs/TROUBLESHOOTING.md">Troubleshooting</a> ·
  <a href="README.fr.md">Version française</a>
</p>

---

> **Context.dev supports this work** through its ambassador program. These tools call Context.dev when a page needs a rendered browser, Markdown, or structured extraction. New Context.dev accounts get **25% off for 6 months** with the code `DAVIS25OFF` or [this link](https://link.context.dev/davis-jerry).


> **Independent community project.** `scrapling-context-dev` is an open-source package from **Web Intelligence Lab**. It is not maintained by Context.dev or by Scrapling. The maintainer (Jerry Davis NDJANA MENGUE) is a Context.dev ambassador. The package stays technically neutral: it documents what Context.dev adds, and where native Scrapling is already enough. It does not send a pull request into Scrapling core.

This package is not on PyPI yet. Install it from GitHub.

---

## Why `scrapling-context-dev`?

- **Opt-in session.** Register `AsyncContextSession` next to `FetcherSession`. Static URLs stay on Scrapling's HTTP fetcher. JavaScript URLs use `sid="context"`.
- **Zero-account start.** `auth_mode="anonymous"` sends no `Authorization` header and ignores `CONTEXT_DEV_API_KEY`.
- **API key when the keyless quota is gone.** `api_key` or `auto` reads an explicit key or `CONTEXT_DEV_API_KEY`. There is no silent fallback after an authenticated failure.
- **Same selectors.** `.css()`, `.xpath()`, `relocate()`, and `response.markdown()` run on the rendered DOM.
- **Honest HTTP.** Cookies, `Authorization`, and proxy options are refused, not forwarded. `Response.status` is a synthetic `200` after a successful render. The target status is `None`. `html.success == false` raises `ContextDevTargetError` instead of an empty page.
- **Quota is not zero quotes.** `429 KEYLESS_LIMIT_REACHED` raises `ContextDevAPIError`. The code is in the exception string. The CLI exits `1`.

---

## 60-second quickstart (zero account)

```bash
pip install "scrapling-context-dev @ git+https://github.com/The-Web-Intelligence-Lab/scrapling-context-dev.git"
scrapling-context doctor
scrapling-context test --mode anonymous --json
scrapling-context scrape https://quotes.toscrape.com/js/ --markdown --mode anonymous --json
```

![scrapling-context --help](docs/assets/cli/scrapling-context-help.png)

![scrapling-context doctor](docs/assets/cli/scrapling-context-doctor.png)

![scrapling-context capabilities](docs/assets/cli/scrapling-context-capabilities.png)

> **Keyless note.** Anonymous access follows Context.dev's IP, VPN, and daily quota rules (`KEYLESS_UNAVAILABLE`, `KEYLESS_LIMIT_REACHED`). Switch with `export CONTEXT_DEV_API_KEY=...` and `--mode api_key` or `auto`.
>
> **Empty page versus quota.** A rendered page with zero `.quote` nodes is still a `Response`. A quota error never reaches `parse`. See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

### Option 1 — One request through `SessionManager`

```python
import asyncio
from scrapling.spiders import Request, SessionManager
from scrapling_context_dev import AsyncContextSession, ContextDevAPIError

async def main() -> None:
    manager = SessionManager()
    manager.add("context", AsyncContextSession(auth_mode="anonymous"), default=True)
    async with manager:
        try:
            page = await manager.fetch(Request("https://quotes.toscrape.com/js/"))
        except ContextDevAPIError as exc:
            print(f"{exc.error_code}: quota or API failure, not an empty catalog")
            return
        print(page.css(".quote .text::text").getall())

asyncio.run(main())
```

### Option 2 — Spider: native fetcher and Context.dev on the same URL

`examples/compare_spider.py` registers both sessions. Call `spider.start()` from synchronous code. `anyio.run` inside `Spider.start()` fails if an event loop is already running.

```python
from scrapling.fetchers import FetcherSession
from scrapling.spiders import Request, Spider
from scrapling_context_dev import AsyncContextSession

class NativeAndContextSpider(Spider):
    name = "native_and_context"

    def configure_sessions(self, manager) -> None:
        manager.add("native", FetcherSession())
        manager.add("context", AsyncContextSession(auth_mode="auto", include_markdown=True))

    async def start_requests(self):
        url = "https://quotes.toscrape.com/js/"
        yield Request(url, sid="native", callback=self.parse_native)
        yield Request(url, sid="context", callback=self.parse_context, include_markdown=True)

    async def parse_native(self, response):
        yield {"kind": "native", "quotes": len(response.css(".quote .text::text").getall())}

    async def parse_context(self, response):
        meta = response.meta["context_dev"]
        yield {
            "kind": "context",
            "quotes": len(response.css(".quote .text::text").getall()),
            "markdown_chars": len(meta["markdown"] or ""),
            "credits_consumed": meta["credits_consumed"],
            "request_id": meta["request_id"],
        }

    async def parse(self, response):
        if False:
            yield None

NativeAndContextSpider(["https://quotes.toscrape.com/js/"]).start()
```

Measured on 2026-12-10: native HTTP found **0** quotes on `/js/`. Context.dev found **10**. Scrapling `relocate()` then matched the other quote nodes from the first one. Full table: [docs/BENCHMARK.md](docs/BENCHMARK.md).

---

## Upgrade to an API key (no selector rewrite)

```bash
export CONTEXT_DEV_API_KEY="ctxt_..."
scrapling-context scrape https://quotes.toscrape.com/js/ --mode api_key
```

Or pass `AsyncContextSession(auth_mode="api_key", api_key=os.environ["CONTEXT_DEV_API_KEY"])`.

This package does not ship an OAuth browser login. That command stays `scrapy-context auth login`. Here, `scrapling-context auth set-key` stores an API key in the OS keyring (`pip install 'scrapling-context-dev[auth]'`). `auto` and `api_key` read it when `CONTEXT_DEV_API_KEY` is unset. The CLI never prints the key.

![scrapling-context auth status](docs/assets/cli/scrapling-context-auth-status.png)

Authenticated HTML or Markdown calls billed **1 credit** each on the 2026-12-10 benchmark. `meta["context_dev"]["credits_consumed"]` records the value Context.dev returned.

| Mode | Credential | Reads `CONTEXT_DEV_API_KEY`? | After `401` / `402` |
|---|---|---|---|
| `"anonymous"` | None | No | Stays anonymous. The error is raised. |
| `"api_key"` | Argument or env | Yes | Raised. Never downgraded to anonymous. |
| `"auto"` | Env if set, otherwise anonymous | Only when the variable is set | Raised. No silent downgrade. |

---

## What lands on the Scrapling `Response`

| Field | Meaning |
|---|---|
| `response.status` | Synthetic `200` after a successful render |
| `response.meta["context_dev"]["status_is_synthetic"]` | `True` |
| `response.meta["context_dev"]["target_status_code"]` | `None` |
| `response.meta["context_dev"]["markdown"]` | Context.dev Markdown when requested, else `None` |
| `response.meta["context_dev"]["credits_consumed"]` | Integer from `key_metadata`, or `None` keyless |
| `response.meta["context_dev"]["request_id"]` | Context.dev request id |
| `response.markdown()` | Scrapling's own converter (`scrapling[rag]`, already required) |
| `response.relocate(first_quote)` | Adaptive match of similar nodes in that DOM |

Headers `Cookie`, `Authorization`, proxies, and any method other than `GET` raise `ContextDevUnsupportedRequestError` before the network call.

---

## CLI captures

Local run of `scrapling-context` 0.1.2. No API key was set in that shell, and none is shown.

![scrapling-context --help](docs/assets/cli/scrapling-context-help.png)

![scrapling-context doctor](docs/assets/cli/scrapling-context-doctor.png)

![scrapling-context capabilities](docs/assets/cli/scrapling-context-capabilities.png)

![scrapling-context auth status](docs/assets/cli/scrapling-context-auth-status.png)

## Documentation

- [CLI](docs/CLI.md) — `scrapling-context scrape`, exit codes, flags.
- [Session, metadata, and limits](docs/SETTINGS.md) — constructor arguments and the `context_dev` meta dict.
- [Architecture and benchmark](docs/ARCHITECTURE.md) — request flow, synthetic status, live numbers.
- [Troubleshooting](docs/TROUBLESHOOTING.md) — quota, empty catalogs, `Spider.start()`, import errors.
- [CI and headless use](docs/DEPLOYMENT.md) — API key in CI, what the workflow runs.
- [Benchmark table](docs/BENCHMARK.md) — four live sites, native versus Context.dev.
- [Security](SECURITY.md) and [Privacy](PRIVACY.md).
- [Examples](examples/compare_spider.py).
- [Version française](README.fr.md).

---

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md). Licensed under Apache-2.0. See [LICENSE](LICENSE).
