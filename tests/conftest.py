"""Test fixtures that replace every network call (Wikipedia, Wikidata, Commons) with in-memory fakes."""

import os

os.environ.setdefault("TELEGRAM_TOKEN", "fake-token")
os.environ.setdefault("WIKI_DISABLE_AUTH", "1")

import socket  # noqa: E402
from types import SimpleNamespace  # noqa: E402
from urllib.parse import quote, unquote  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402

from wikibot import parser, wiki  # noqa: E402

GREGORIAN = "http://www.wikidata.org/entity/Q1985727"
MALE = "Q6581097"
FEMALE = "Q6581072"


class FakePage:
    def __init__(self, title: str):
        self._title = title

    def title(self) -> str:
        return self._title

    def full_url(self) -> str:
        return f"https://uk.wikipedia.org/wiki/{quote(self._title.replace(' ', '_'))}"

    def __str__(self) -> str:
        return f"[[uk:{self._title}]]"


def claim(target):
    return SimpleNamespace(target=target)


def date(year: int, month: int, day: int):
    return SimpleNamespace(year=year, month=month, day=day, calendarmodel=GREGORIAN)


def gender(qid: str):
    return SimpleNamespace(title=lambda: qid)


def image(file_name: str):
    return SimpleNamespace(
        get_file_url=lambda url_width=None: f"https://upload.wikimedia.org/wikipedia/commons/thumb/{file_name}",
        latest_file_info=SimpleNamespace(descriptionurl=f"https://commons.wikimedia.org/wiki/File:{file_name}"),
    )


PAGES = {
    "Київ": {
        "extract": "Ки́їв — столиця України.\n== Історія ==\nДавнє місто.",
        "claims": {
            "P625": [claim(SimpleNamespace(lat=50.450001, lon=30.523333))],
            "P18": [claim(image("Kyiv_(234807751).jpeg"))],
            "P373": [claim("Kyiv")],
        },
    },
    "Львів": {
        "extract": "Львів — місто на заході України, адміністративний центр Львівської області.",
        "claims": {"P625": [claim(SimpleNamespace(lat=49.8425, lon=24.032222))]},
    },
    "Джордж Буш старший": {
        "title": "Джордж Герберт Вокер Буш",
        "claims": {
            "P21": [claim(gender(MALE))],
            "P569": [claim(date(1924, 6, 12))],
            "P570": [claim(date(2018, 11, 30))],
        },
    },
    "Рейган": {
        "title": "Рональд Рейган",
        "claims": {
            "P21": [claim(gender(MALE))],
            "P569": [claim(date(1911, 2, 6))],
            "P18": [claim(image("Official_Portrait_of_President_Reagan_1981.jpg"))],
            "P373": [claim("Ronald Reagan")],
        },
    },
}
PAGES["Рейґан"] = PAGES["Рейган"]
PAGES_BY_TITLE = {data.get("title", query): data for query, data in PAGES.items()}

# Wikipedia article URLs (path after /wiki/) that exist, and redirects to them.
WIKI_ARTICLES = {"Рейган", "Шаблон:Other_text_but_not_diff"}
WIKI_REDIRECTS = {"рейган": "Рейган"}
JPEG_BYTES = b"\xff\xd8\xff\xe0fake-jpeg"


class FakeRequest:
    def __init__(self, params):
        self.params = params

    def submit(self):
        title = self.params["titles"]
        data = PAGES_BY_TITLE.get(title, {})
        if "extract" not in data:
            return {"query": {"pages": {"-1": {"title": title, "missing": ""}}}}
        return {"query": {"pages": {"1": {"title": title, "extract": data["extract"]}}}}


class FakeSite:
    def __init__(self, *args, **kwargs):
        pass

    def login(self):
        pass

    def search(self, query, **kwargs):
        data = PAGES.get(query)
        return [FakePage(data.get("title", query))] if data else []

    def randompages(self, **kwargs):
        return [FakePage("Київ")]

    def simple_request(self, **params):
        return FakeRequest(params)


def item_from_page(page):
    return SimpleNamespace(claims=PAGES_BY_TITLE[page.title()].get("claims", {}))


def http_handler(request: httpx.Request) -> httpx.Response:
    url = request.url
    if url.host == "uk.wikipedia.org" and url.path.startswith("/wiki/"):
        title = unquote(url.path.removeprefix("/wiki/"))
        if title in WIKI_ARTICLES:
            return httpx.Response(200, text="<html></html>")
        if title in WIKI_REDIRECTS:
            return httpx.Response(301, headers={"location": f"/wiki/{quote(WIKI_REDIRECTS[title])}"})
        return httpx.Response(404)
    if url.host == "upload.wikimedia.org":
        return httpx.Response(200, content=JPEG_BYTES, headers={"content-type": "image/jpeg"})
    return httpx.Response(404)


class MockedAsyncClient(httpx.AsyncClient):
    def __init__(self, *args, **kwargs):
        kwargs.pop("http2", None)
        super().__init__(*args, transport=httpx.MockTransport(http_handler), **kwargs)


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def guard(*args, **kwargs):
        raise RuntimeError("Network access is disabled in tests")

    monkeypatch.setattr(socket.socket, "connect", guard)
    monkeypatch.setattr(socket, "create_connection", guard)
    monkeypatch.setattr(wiki.pywikibot, "Site", FakeSite)
    monkeypatch.setattr(wiki.pywikibot.ItemPage, "fromPage", staticmethod(item_from_page))
    monkeypatch.setattr(parser, "AsyncClient", MockedAsyncClient)
