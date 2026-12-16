# Changelog

## [0.1.3] - 2026-12-16
### Changed
- Verify that Scrapling still reads Markdown when Context.dev reports its source. The adapter continues to request HTML and optional Markdown through HTTPX.
- Clarify how to mix native and hosted sessions, with a recorded comparison and updated package metadata.

## [0.1.2] - 2026-12-10
### Added
- `scrapling-context` commands `version`, `doctor`, `capabilities`, `test`, `scrape`, and `auth status|set-key|remove-key`.
- Optional `[auth]` extra stores the API key in the OS keyring. `auto` and `api_key` read it after the environment variable. The CLI never prints the key.
- OAuth browser login stays on `scrapy-context`.

## [0.1.1] - 2026-12-10
### Added
- `examples/compare_spider.py` runs the same URL through Scrapling's native fetcher and `AsyncContextSession`.
- Response metadata includes `credits_consumed` from `key_metadata`.
- Benchmark of four live sites in `docs/BENCHMARK.md`.

### Changed
- README, French README, and `docs/` rewritten to the same depth as `scrapy-context-dev`: quickstart, session options, auth table, benchmark, troubleshooting, privacy.

### Fixed
- Depend on `scrapling[fetchers,rag]` so `SessionManager` and `response.markdown()` import.
- API error strings include `error_code`, so a host that stores `str(exc)` still shows `KEYLESS_LIMIT_REACHED`.

## [0.1.0] - 2026-12-10
### Added
- `AsyncContextSession` for Scrapling `SessionManager` (`fetch`, `_is_alive`, async context manager).
- Anonymous, API key, and auto authentication against `POST /v1/web/scrape`.
- `KEYLESS_LIMIT_REACHED` and target render failures raise. They are not returned as an empty `Response`.
- Client-side refusal of non-GET requests, embedded credentials, and non-public targets.
