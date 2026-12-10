# Session arguments and response metadata

> **Context.dev supports this work** through its ambassador program. These tools call Context.dev when a page needs a rendered browser, Markdown, or structured extraction. New Context.dev accounts get **25% off for 6 months** with the code `DAVIS25OFF` or [this link](https://link.context.dev/davis-jerry).


`scrapling-context capabilities` is the short list of formats behind these arguments.

![scrapling-context capabilities](assets/cli/scrapling-context-capabilities.png)

## `AsyncContextSession`

| Argument | Default | Effect |
|---|---|---|
| `auth_mode` | `"auto"` | `anonymous`, `api_key`, or `auto` |
| `api_key` | `None` | Explicit key. Forbidden when `auth_mode="anonymous"`. |
| `base_url` | `https://api.context.dev/v1` | Must be HTTPS, except loopback tests |
| `timeout` | `120` | Seconds for the Context.dev call |
| `include_markdown` | `False` | Ask Context.dev for Markdown on every `fetch` |
| `block_private_urls` | `True` | Refuse localhost, `.local`, and non-public IPs before the request |

Per-call `fetch(url, include_markdown=...)` overrides the session default for that request.

## Refused `fetch` keyword arguments

`method` other than `GET`, `headers`, `extra_headers`, `cookies`, `proxy`, `proxies`, `data`, `json`, `body`, `impersonate`, `stealth`, `stealthy_headers`, `auth`, and any other keyword. The call raises `ContextDevUnsupportedRequestError` and does not touch the network.

`SessionManager` passes `Request` keyword arguments through. Put `include_markdown=True` on the `Request`. Do not put Scrapling stealth options on a Context.dev request.

## `response.meta["context_dev"]`

| Key | Type | Meaning |
|---|---|---|
| `request_id` | `str` or `None` | Provider request id |
| `auth_mode` | `str` | `anonymous` or `api_key` actually used |
| `markdown` | `str` or `None` | Provider Markdown |
| `credits_consumed` | `int` or `None` | From `key_metadata.credits_consumed` |
| `status_is_synthetic` | `True` | The `200` is not the target's HTTP status |
| `target_status_code` | `None` | Context.dev does not return it |

Response headers also include `content-type: text/html; charset=utf-8`, `x-context-dev-status-is-synthetic: true`, and `x-context-dev-request-id` when a request id exists.

## Spider

`configure_sessions` must add at least one session. The fingerprint includes `sid`, so the same URL can be fetched once as `native` and once as `context` without being dropped as a duplicate.

`Spider.start()` is synchronous. Run it from a normal `python` process, not from inside `asyncio.run`.
