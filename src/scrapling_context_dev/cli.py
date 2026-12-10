"""``scrapling-context`` command line.

Commands: ``version``, ``doctor``, ``capabilities``, ``test``, ``scrape``,
and ``auth status|set-key|remove-key``. OAuth browser login stays in
``scrapy-context``. This CLI stores an API key only.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version as dist_version
from typing import Any

from . import __version__
from .client import read_stored_api_key
from .errors import ContextDevAPIError, ContextDevError
from .session import AsyncContextSession

SERVICE = "scrapling-context-dev"
PROG = "scrapling-context"


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command == "version":
        print(__version__)
        return 0
    if args.command == "doctor":
        return _print(doctor_report(), as_json=args.json)
    if args.command == "capabilities":
        return _print(capabilities_report(), as_json=args.json)
    if args.command == "auth":
        return _auth(args)
    if args.command in ("test", "scrape"):
        import asyncio

        return asyncio.run(_scrape_command(args))
    parser.error(f"unknown command {args.command}")
    return 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=PROG,
        description="Context.dev command line for Scrapling sessions.",
    )
    parser.add_argument("--version", action="version", version=f"{PROG} {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    version_cmd = sub.add_parser("version", help="Print the package version")
    version_cmd.set_defaults(json=False)
    for name, help_text in (
        ("doctor", "Check Python, Scrapling, httpx, and whether a key is configured"),
        ("capabilities", "List formats this package sends to /v1/web/scrape"),
    ):
        cmd = sub.add_parser(name, help=help_text)
        cmd.add_argument("--json", action="store_true")
    test = sub.add_parser("test", help="Render one URL and print counts")
    scrape = sub.add_parser("scrape", help="Render one URL and print counts")
    for cmd in (test, scrape):
        cmd.add_argument("--json", action="store_true")
        cmd.add_argument("--markdown", action="store_true")
        cmd.add_argument("--mode", choices=("anonymous", "api_key", "auto"), default="auto")
    test.add_argument("--url", default="https://example.com")
    scrape.add_argument("url")
    auth = sub.add_parser("auth", help="Store or inspect an API key. Does not print the key.")
    auth_sub = auth.add_subparsers(dest="auth_command", required=True)
    status = auth_sub.add_parser("status", help="Show whether a key is set, never the key itself")
    status.add_argument("--json", action="store_true")
    auth_sub.add_parser("set-key", help="Save an API key in the OS keyring (hidden prompt)")
    auth_sub.add_parser("remove-key", help="Delete the API key from the OS keyring")
    return parser


def doctor_report() -> dict[str, Any]:
    stored, keyring_error = read_stored_api_key(SERVICE)
    try:
        import keyring  # noqa: F401

        keyring_installed = True
    except ImportError:
        keyring_installed = False
    return {
        "package": __version__,
        "python": sys.version.split()[0],
        "httpx": _dist("httpx"),
        "scrapling": _dist("scrapling"),
        "context_dev_api_key_set": bool(os.environ.get("CONTEXT_DEV_API_KEY", "").strip()),
        "keyring_installed": keyring_installed,
        "keyring_error": keyring_error,
        "stored_api_key": stored is not None,
        "oauth_browser_login": False,
    }


def capabilities_report() -> dict[str, Any]:
    return {
        "endpoint": "POST /v1/web/scrape",
        "formats": [
            {"name": "html", "anonymous": True, "extra_credits": 0},
            {"name": "markdown", "anonymous": True, "extra_credits": 0},
        ],
        "auth_modes": ["anonymous", "api_key", "auto"],
        "oauth_browser_login": False,
        "notes": [
            "Anonymous calls are not billed and send no Authorization header.",
            "An authenticated HTML or Markdown call billed 1 credit on 2026-12-10.",
            "Browser OAuth login is scrapy-context auth login, not this CLI.",
        ],
    }


def _auth(args: argparse.Namespace) -> int:
    if args.auth_command == "status":
        report = doctor_report()
        payload = {
            "context_dev_api_key_set": report["context_dev_api_key_set"],
            "stored_api_key": report["stored_api_key"],
            "keyring_installed": report["keyring_installed"],
            "keyring_error": report["keyring_error"],
        }
        return _print(payload, as_json=args.json)
    if args.auth_command == "set-key":
        return _set_key()
    if args.auth_command == "remove-key":
        return _remove_key()
    return 2


def _set_key() -> int:
    import getpass

    try:
        import keyring
    except ImportError:
        print("pip install 'scrapling-context-dev[auth]'", file=sys.stderr)
        return 1
    secret = getpass.getpass("Context.dev API key: ")
    if not secret.strip():
        print("Empty key.", file=sys.stderr)
        return 2
    keyring.set_password(SERVICE, "api_key", secret.strip())
    print("API key stored in the OS keyring. The value was not printed.")
    return 0


def _remove_key() -> int:
    try:
        import keyring
        from keyring.errors import PasswordDeleteError
    except ImportError:
        print("pip install 'scrapling-context-dev[auth]'", file=sys.stderr)
        return 1
    try:
        keyring.delete_password(SERVICE, "api_key")
    except PasswordDeleteError:
        print("No stored API key.")
        return 0
    print("Stored API key removed.")
    return 0


async def _scrape_command(args: argparse.Namespace) -> int:
    url = args.url
    session = AsyncContextSession(auth_mode=args.mode, include_markdown=args.markdown)
    try:
        response = await session.fetch(url, include_markdown=args.markdown)
    except ContextDevAPIError as exc:
        _print_api_error(exc, as_json=args.json)
        return 1
    except ContextDevError as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}))
        else:
            print(f"Error: {exc}", file=sys.stderr)
        return 1
    finally:
        await session.aclose()
    meta = response.meta["context_dev"]
    payload = {
        "ok": True,
        "url": response.url,
        "auth_mode": meta["auth_mode"],
        "request_id": meta["request_id"],
        "html_chars": len(response.body),
        "markdown_chars": len(meta["markdown"] or ""),
        "credits_consumed": meta["credits_consumed"],
        "status_is_synthetic": meta["status_is_synthetic"],
        "quote_count": len(response.css(".quote .text::text").getall()),
    }
    if args.json:
        print(json.dumps(payload))
    else:
        for key, value in payload.items():
            if key != "ok":
                print(f"{key}: {value}")
    return 0


def _print_api_error(exc: ContextDevAPIError, *, as_json: bool) -> None:
    payload = {
        "ok": False,
        "status_code": exc.status_code,
        "error_code": exc.error_code,
        "request_id": exc.request_id,
        "message": str(exc),
        "empty_page": False,
    }
    if as_json:
        print(json.dumps(payload))
        return
    print(f"API error HTTP {exc.status_code} ({exc.error_code}): {exc}", file=sys.stderr)
    if exc.error_code == "KEYLESS_LIMIT_REACHED":
        print("This is a quota failure, not an empty page.", file=sys.stderr)


def _print(payload: dict[str, Any], *, as_json: bool) -> int:
    if as_json:
        print(json.dumps(payload))
        return 0
    for key, value in payload.items():
        print(f"{key}: {value}")
    return 0


def _dist(name: str) -> str | None:
    try:
        return dist_version(name)
    except PackageNotFoundError:
        return None


if __name__ == "__main__":
    raise SystemExit(main())
