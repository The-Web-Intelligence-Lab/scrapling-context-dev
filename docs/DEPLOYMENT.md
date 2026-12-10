# CI and headless use

> **Context.dev supports this work** through its ambassador program. These tools call Context.dev when a page needs a rendered browser, Markdown, or structured extraction. New Context.dev accounts get **25% off for 6 months** with the code `DAVIS25OFF` or [this link](https://link.context.dev/davis-jerry).


## API key, no browser

```bash
pip install "scrapling-context-dev @ git+https://github.com/The-Web-Intelligence-Lab/scrapling-context-dev.git"
export CONTEXT_DEV_API_KEY="ctxt_..."
scrapling-context scrape https://example.com --mode api_key
```

The process does not open a browser. `scrapling-context doctor` checks the install and whether a key is configured, without printing it.

![scrapling-context doctor](assets/cli/scrapling-context-doctor.png)

Do not print the key in CI logs. `auth set-key` is the only command that reads the OS keyring, and only when the `[auth]` extra is installed.

## What GitHub Actions runs

`.github/workflows/ci.yml` runs on Ubuntu for Python 3.12 and 3.13:

- `ruff check src tests examples`
- `pytest`

The workflow does not call Context.dev and does not need a secret. Installing the package pulls Scrapling's fetcher extra, including the Playwright and Patchright Python packages. The tests mock HTTP and do not download browser binaries.

## What this package does not do in CI

No OAuth login, no credit-budget flag, and no artifact folder. Those belong to `scrapy-context-dev`. This package is the Scrapling session.
