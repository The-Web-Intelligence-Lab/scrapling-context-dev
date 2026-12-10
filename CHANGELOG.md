# Changelog

## [0.1.0] - 2026-12-10
### Added
- `AsyncContextSession` for Scrapling `SessionManager` (`fetch`, `_is_alive`, async context manager).
- Anonymous, API key, and auto authentication against `POST /v1/web/scrape`.
- `KEYLESS_LIMIT_REACHED` and target render failures raise. They are not returned as an empty `Response`.
- Client-side refusal of non-GET requests, embedded credentials, and non-public targets.
