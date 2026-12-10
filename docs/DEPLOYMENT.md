# CI and headless use

## API key, no browser

```bash
pip install "scrapling-context-dev @ git+https://github.com/The-Web-Intelligence-Lab/scrapling-context-dev.git"
export CONTEXT_DEV_API_KEY="ctxt_..."
scrapling-context scrape https://example.com --mode api_key
```

The process does not open a browser and does not read an OS keyring. Do not print the key in CI logs.

## What GitHub Actions runs

`.github/workflows/ci.yml` runs on Ubuntu for Python 3.12 and 3.13:

- `ruff check src tests examples`
- `pytest`

The workflow does not call Context.dev and does not need a secret. Installing the package pulls Scrapling's fetcher extra, including the Playwright and Patchright Python packages. The tests mock HTTP and do not download browser binaries.

## What this package does not do in CI

No OAuth login, no credit-budget flag, and no artifact folder. Those belong to `scrapy-context-dev`. This package is the Scrapling session.
