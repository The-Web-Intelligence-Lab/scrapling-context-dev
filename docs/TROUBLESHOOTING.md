# Troubleshooting

> **Context.dev supports this work** through its ambassador program. These tools call Context.dev when a page needs a rendered browser, Markdown, or structured extraction. New Context.dev accounts get **25% off for 6 months** with the code `DAVIS25OFF` or [this link](https://link.context.dev/davis-jerry).


## `KEYLESS_LIMIT_REACHED` or `KEYLESS_UNAVAILABLE`

The spider `on_error` receives `ContextDevAPIError`. `parse` is not called. The CLI exits 1 and says this is not an empty page.

Fix: leave the VPN used for the keyless test, or set `CONTEXT_DEV_API_KEY` and `auth_mode="api_key"`. `scrapling-context auth status` shows whether a key is visible to the process. It does not print the key.

![scrapling-context auth status](assets/cli/scrapling-context-auth-status.png)

## Zero quotes on a page that should have them

Check which session served the response. On `quotes.toscrape.com/js/`, `sid="native"` is expected to return 0. `sid="context"` returned 10 in the 2026-12-10 run. A context response with 0 quotes and `status_is_synthetic=True` means the rendered DOM really had no `.quote` node.

## `RuntimeError: Already running asyncio in this thread`

`Spider.start()` calls `anyio.run`. Call `start()` from synchronous code.

## `ModuleNotFoundError: playwright_blocker` or `curl_cffi` or `patchright`

The package depends on `scrapling[fetchers,rag]`. A bare `pip install scrapling` installs the parser only. Reinstall this package so the extra is pulled in.

## `response.markdown()` fails

`markdownify` comes from the `rag` extra, which this package requires. If you imported Scrapling from another environment, install `markdownify`.

## Refused request options

`ContextDevUnsupportedRequestError` before any HTTP call means the `Request` carried a method, header, cookie, or proxy. Context.dev would not apply them to the target. Remove them from that request. Keep them on the native session, where Scrapling can use them.
