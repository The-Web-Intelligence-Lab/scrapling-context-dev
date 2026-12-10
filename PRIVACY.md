# Privacy — `scrapling-context-dev`

> **Context.dev supports this work** through its ambassador program. These tools call Context.dev when a page needs a rendered browser, Markdown, or structured extraction. New Context.dev accounts get **25% off for 6 months** with the code `DAVIS25OFF` or [this link](https://link.context.dev/davis-jerry).


**Effective date:** 2026-12-10

## Independence

This package is maintained under Web Intelligence Lab. It is not an official product of Context.dev or Scrapling.

## Telemetry

The package sends no analytics, crash reports, or usage tracking to Web Intelligence Lab. Traffic goes to Context.dev when you call `AsyncContextSession`, and to the target site when you use Scrapling's native `FetcherSession`.

## Data sent to Context.dev

A context fetch sends the target URL and the format flags (`html`, and `markdown` when requested) to `https://api.context.dev/v1/web/scrape`.

In `api_key` mode the Bearer token is sent to Context.dev. Usage draws on that workspace. Anonymous mode sends no token.

Caller cookies and authorization headers are not forwarded. Do not put secrets in the target URL.

Context.dev's handling of URLs and page content is governed by Context.dev's own privacy policy and terms.

## What is stored

This package does not write API keys or tokens to disk. Pass the key in the process environment or as the `api_key` argument.

## Logs

Avoid logging `api_key` and full URL query strings that contain secrets. The CLI prints the request id, sizes, and auth mode. It does not print the key.
