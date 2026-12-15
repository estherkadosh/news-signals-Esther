"""The polite client, with a fake network."""
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import client  # noqa: E402


@pytest.fixture
def web(monkeypatch):
    seen = []

    def fake(url, headers=None, **_):
        seen.append((url, headers["User-Agent"]))
        return SimpleNamespace(status_code=200, text="User-agent: *\nDisallow: /private")

    monkeypatch.setattr(client.requests, "get", fake)
    monkeypatch.delenv("SCRAPER_CONTACT", raising=False)
    client.rules.cache_clear()
    yield seen
    client.rules.cache_clear()


# 1- robots.txt is obeyed
def test_disallowed_path_is_never_requested(web):
    with pytest.raises(PermissionError):
        client.get("https://example.com/private/page")
    assert [u for u, _ in web] == ["https://example.com/robots.txt"]


def test_allowed_path_uses_the_generic_name(web):
    client.get("https://example.com/open")
    assert web[-1] == ("https://example.com/open", client.NAME)
