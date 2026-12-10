from __future__ import annotations

import json

import httpx
import pytest
import respx

from scrapling_context_dev.cli import main

SCRAPE_URL = "https://api.context.dev/v1/web/scrape"


def test_doctor_and_capabilities_json(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["doctor", "--json"]) == 0
    doctor = json.loads(capsys.readouterr().out)
    assert doctor["oauth_browser_login"] is False
    assert doctor["package"]
    assert main(["capabilities", "--json"]) == 0
    caps = json.loads(capsys.readouterr().out)
    assert caps["formats"][0]["name"] == "html"
    assert "oauth" not in caps["auth_modes"]


def test_version() -> None:
    assert main(["version"]) == 0


def test_scrape_json_success_and_quota(capsys: pytest.CaptureFixture[str]) -> None:
    html = "<html><body><div class='quote'><span class='text'>One</span></div></body></html>"

    def _handler(req: httpx.Request) -> httpx.Response:
        import json as _json

        payload = _json.loads(req.content)
        if str(payload["url"]).endswith("/quota"):
            return httpx.Response(
                429,
                json={"error_code": "KEYLESS_LIMIT_REACHED", "message": "quota", "request_id": "req-q"},
            )
        return httpx.Response(
            200,
            json={
                "url": payload["url"],
                "request_id": "req-ok",
                "html": {"success": True, "data": html},
                "key_metadata": {"credits_consumed": 1},
            },
        )

    with respx.mock:
        respx.post(SCRAPE_URL).mock(side_effect=_handler)
        assert main(["scrape", "https://quotes.example/js", "--mode", "anonymous", "--json"]) == 0
        ok = json.loads(capsys.readouterr().out)
        assert ok["quote_count"] == 1
        assert ok["credits_consumed"] == 1
        assert ok["status_is_synthetic"] is True
        assert main(["test", "--url", "https://quotes.example/quota", "--mode", "anonymous", "--json"]) == 1
        err = json.loads(capsys.readouterr().out)
    assert err["error_code"] == "KEYLESS_LIMIT_REACHED"
    assert err["empty_page"] is False
