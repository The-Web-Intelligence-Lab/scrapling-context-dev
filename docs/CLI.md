# CLI — `scrapling-context`

The CLI renders one URL and prints counts. It does not write a folder of artifacts. It does not log in with OAuth.

## Commands

| Command | What it does | Credits |
|---|---|---|
| `scrapling-context --version` | Print `0.1.1` | 0 |
| `scrapling-context scrape URL [--markdown] [--mode anonymous\|api_key\|auto]` | Render the URL. `--markdown` also requests Context.dev Markdown. | 0 keyless. 1 when the call is authenticated and succeeds. |

## Examples

```bash
scrapling-context scrape https://example.com --mode anonymous
scrapling-context scrape https://quotes.toscrape.com/js/ --markdown --mode auto
```

Success prints `url`, `auth_mode`, `request_id`, `html_chars`, and `markdown_chars` when Markdown was requested.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | HTML was rendered. A page with zero selector matches is still success. The CLI does not count selectors. |
| `1` | `ContextDevAPIError` or another `ContextDevError`. `KEYLESS_LIMIT_REACHED` prints `This is a quota failure, not an empty page.` on stderr. |
| `2` | Bad arguments (`--help` usage). |

`--mode anonymous` never attaches `CONTEXT_DEV_API_KEY`. `--mode api_key` fails immediately when that variable and no other key are missing.
