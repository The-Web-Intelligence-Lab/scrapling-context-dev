# CLI — `scrapling-context`

> **Context.dev supports this work** through its ambassador program. These tools call Context.dev when a page needs a rendered browser, Markdown, or structured extraction. New Context.dev accounts get **25% off for 6 months** with the code `DAVIS25OFF` or [this link](https://link.context.dev/davis-jerry).


Local commands for the Scrapling session. They do not open a browser and they do not write an artifact folder. OAuth PKCE login remains `scrapy-context auth login`.

## Commands

| Command | What it does | Credits |
|---|---|---|
| `scrapling-context --version` / `version` | Print the package version | 0 |
| `scrapling-context doctor [--json]` | Python, Scrapling, httpx, whether an env key or a stored key exists. Never prints the key. | 0 |
| `scrapling-context capabilities [--json]` | HTML and Markdown flags this package sends | 0 |
| `scrapling-context test [--url URL] [--markdown] [--mode MODE] [--json]` | One render. Default URL `https://example.com`. | 0 keyless. 1 if authenticated and the render succeeds. |
| `scrapling-context scrape URL [--markdown] [--mode MODE] [--json]` | Same render, URL is required. Prints `quote_count` from `.quote .text`. | Same |
| `scrapling-context auth status [--json]` | Env key set? Stored key set? | 0 |
| `scrapling-context auth set-key` | Hidden prompt. Saves into the OS keyring. Needs `pip install 'scrapling-context-dev[auth]'`. | 0 |
| `scrapling-context auth remove-key` | Deletes that stored key | 0 |

`auto` and `api_key` read, in order: the `api_key` argument, `CONTEXT_DEV_API_KEY`, then the key stored by `auth set-key`. `anonymous` reads none of them.

## Examples

```bash
scrapling-context doctor --json
scrapling-context capabilities
scrapling-context test --mode anonymous --json
scrapling-context scrape https://quotes.toscrape.com/js/ --markdown --mode auto --json
scrapling-context auth set-key
```

![scrapling-context --help](assets/cli/scrapling-context-help.png)

![scrapling-context doctor](assets/cli/scrapling-context-doctor.png)

![scrapling-context capabilities](assets/cli/scrapling-context-capabilities.png)

![scrapling-context auth status](assets/cli/scrapling-context-auth-status.png)

Success prints `url`, `auth_mode`, `request_id`, `html_chars`, `markdown_chars`, `credits_consumed`, and `quote_count`. `--json` prints one object. A quota error is `{"ok": false, "empty_page": false, "error_code": "KEYLESS_LIMIT_REACHED"}` and exit `1`.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | HTML was rendered. `quote_count` may be 0. That is still success. |
| `1` | API error, client error, or keyring missing for `auth set-key`. |
| `2` | Bad arguments or an empty key at the prompt. |
