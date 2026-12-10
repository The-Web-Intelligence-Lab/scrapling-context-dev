"""Small CLI: ``scrapling-context scrape URL``."""

from __future__ import annotations

import argparse
import asyncio
import sys

from . import __version__
from .errors import ContextDevAPIError, ContextDevError
from .session import AsyncContextSession


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="scrapling-context")
    parser.add_argument("--version", action="version", version=f"scrapling-context {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    scrape = sub.add_parser("scrape", help="Render one URL through Context.dev")
    scrape.add_argument("url")
    scrape.add_argument("--markdown", action="store_true")
    scrape.add_argument("--mode", choices=("anonymous", "api_key", "auto"), default="auto")
    args = parser.parse_args(argv)
    return asyncio.run(_scrape(args.url, include_markdown=args.markdown, auth_mode=args.mode))


async def _scrape(url: str, *, include_markdown: bool, auth_mode: str) -> int:
    session = AsyncContextSession(auth_mode=auth_mode, include_markdown=include_markdown)
    try:
        response = await session.fetch(url, include_markdown=include_markdown)
    except ContextDevAPIError as exc:
        print(f"API error HTTP {exc.status_code} ({exc.error_code}): {exc}", file=sys.stderr)
        if exc.error_code == "KEYLESS_LIMIT_REACHED":
            print("This is a quota failure, not an empty page.", file=sys.stderr)
        return 1
    except ContextDevError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        await session.aclose()
    meta = response.meta["context_dev"]
    print(f"url: {response.url}")
    print(f"auth_mode: {meta['auth_mode']}")
    print(f"request_id: {meta['request_id']}")
    print(f"html_chars: {len(response.body)}")
    if meta["markdown"] is not None:
        print(f"markdown_chars: {len(meta['markdown'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
