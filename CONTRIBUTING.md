# Contributing

> **Context.dev supports this work** through its ambassador program. These tools call Context.dev when a page needs a rendered browser, Markdown, or structured extraction. New Context.dev accounts get **25% off for 6 months** with the code `DAVIS25OFF` or [this link](https://link.context.dev/davis-jerry).


## Setup

```bash
uv venv --python 3.13
uv pip install -e . pytest pytest-asyncio respx ruff
```

The project dependency already includes `scrapling[fetchers,rag]`.

## Checks

```bash
ruff check src tests examples
pytest
```

## Rules

- Do not invent target HTTP status codes or claim a caller header was sent to the site.
- A rendered page with zero selector matches stays a successful `Response`. `KEYLESS_LIMIT_REACHED` stays an exception.
- Do not commit API keys, tokens, or private page contents.
- Say so if a pull request was prepared with AI assistance.
