#!/usr/bin/env python3
"""Validate every locale page and local link, optionally on the deployed site."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from html.parser import HTMLParser
from urllib.parse import parse_qs, unquote, urljoin, urlsplit
from urllib.request import urlopen
from xml.etree import ElementTree

from render_locales import APP_ID, CAMPAIGN_PROVIDER, LOCALES, ORIGIN, PAGES, ROOT, path

REGIONAL_DOWNLOADS = {
    "ar-EG": ("eg", "privela-web-eg"),
    "ar-SA": ("sa", "privela-web-sa"),
    "ja": ("jp", "privela-web-jp"),
    "zh-Hant": ("tw", "privela-web-tw"),
}


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.elements = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))

    def attrs(self, tag, **filters):
        return [attrs for name, attrs in self.elements if name == tag
                and all(attrs.get(key) == value for key, value in filters.items())]

    def ids(self):
        return {attrs["id"] for _, attrs in self.elements if "id" in attrs}


def verify(base):
    @lru_cache(maxsize=None)
    def read(url):
        if base:
            with urlopen(base + url, timeout=18) as response:
                assert response.status == 200, (url, response.status)
                return response.read()
        resolved = ROOT / unquote(url).lstrip("/")
        return (resolved / "index.html" if resolved.is_dir() else resolved).read_bytes()

    def parse(url):
        return Page(read(url).decode("utf-8"))

    def verify_page(entry):
        locale, topic = entry
        url = path(locale, topic)
        page = parse(url)
        expected = {key: path(key, topic) for key in LOCALES}
        assert page.attrs("html")[0]["lang"] == locale, url
        assert page.attrs("html")[0].get("dir") == ("rtl" if locale in {"ar-EG", "ar-SA"} else None), url
        assert [x["href"] for x in page.attrs("link", rel="canonical")] == [ORIGIN + url], url
        alternate = page.attrs("link", rel="alternate")
        assert len(alternate) == len(LOCALES) + 1, url
        assert {item["hreflang"]: item["href"] for item in alternate} == {
            key: ORIGIN + target for key, target in dict(expected, **{"x-default": expected["en"]}).items()
        }, url
        assert len(page.attrs("h1")) == 1, url
        assert len(page.attrs("details", **{"class": "locale-picker"})) == 1, url
        menu = [link for link in page.attrs("a") if "lang" in link and "hreflang" in link]
        assert Counter((link["lang"], link["hreflang"], link["href"]) for link in menu) == Counter({
            (key, key, target): 1 for key, target in expected.items()
        }), url
        assert [link["href"] for link in menu if link.get("aria-current") == "page"] == [url], url
        if locale in {"ar-EG", "ar-SA", "ja"} and topic in ("", "calculator-photo-vault"):
            screenshot_slug = "ar-sa" if locale == "ar-EG" else locale.lower()
            shots = ("calculator-lock", "private-albums") if not topic else ("calculator-lock",)
            images = {img["src"]: img for img in page.attrs("img")}
            for shot in shots:
                stem = f"/assets/seo/{shot}-{screenshot_slug}"
                image = images[f"{stem}-360.jpg"]
                assert image["srcset"] == f"{stem}-360.jpg 360w, {stem}-720.jpg 720w", url
                assert (image["width"], image["height"]) == ("720", "1560"), url
        links = page.attrs("a")
        if not topic:
            assert "guides" in page.ids(), url
            assert all(path(locale, guide) in {x.get("href") for x in links} for guide in PAGES[1:]), url
        apple_links = [
            parts for link in links
            if (parts := urlsplit(link.get("href", ""))).netloc == "apps.apple.com"
            and f"id{APP_ID}" in parts.path
        ]
        assert apple_links, url
        country = LOCALES[locale][2]
        topic_campaigns = {
            "calculator-photo-vault": "privela-web-calculator",
            "import-live-photos": "privela-web-live",
            "transfer-private-vault": "privela-web-transfer",
            "hide-photos-and-videos": "privela-web-hide",
            "add-watermark-to-photos": "privela-web-watermark",
            "remove-photo-location": "privela-web-gps",
            "offline-photo-vault": "privela-web-offline",
        }
        campaign = topic_campaigns[topic] if topic else REGIONAL_DOWNLOADS.get(locale, (country, "privela-web-home"))[1]
        expected_query = {"pt": [CAMPAIGN_PROVIDER], "ct": [campaign], "mt": ["8"]}
        if topic in ("", "calculator-photo-vault") and locale in {"en", "ja", "ar-SA", "ar-EG", "zh-Hant"}:
            expected_query["ppid"] = ["1d3f1a4d-ecc1-4893-8f64-69b732425aab"]
        if locale == "en" and topic == "import-live-photos":
            expected_query["ppid"] = ["1567bd72-09d2-46ec-8ae3-8d2e8888960e"]
        if locale == "en" and topic in {"transfer-private-vault", "hide-photos-and-videos", "offline-photo-vault"}:
            expected_query["ppid"] = ["719dbbf9-5b30-448e-9c52-6f6c23c82a60"]
        expected_path = f"/{country}/app/id{APP_ID}" if country else f"/app/id{APP_ID}"
        assert all(parts.scheme == "https" and parts.path == expected_path
                   and parse_qs(parts.query) == expected_query for parts in apple_links), url
        if topic:
            assert len(page.attrs("script", type="application/ld+json")) == 1, url
            assert all(path(locale, guide) in {x.get("href") for x in links} for guide in PAGES[1:] if guide != topic), url
        return page

    entries = [(locale, topic) for locale in LOCALES for topic in PAGES]
    with ThreadPoolExecutor(max_workers=8) as pool:
        pages = dict(zip((path(*entry) for entry in entries), pool.map(verify_page, entries)))

        sitemap = ElementTree.fromstring(read("/sitemap.xml"))
        locations = [loc.text for loc in sitemap.findall(".//{*}loc")]
        assert len(locations) == len(set(locations)), "Duplicate sitemap entries"
        assert set(locations) == {ORIGIN + url for url in (*pages, "/support.html", "/privacy.html", "/terms.html")}, "Unexpected sitemap URLs"

        targets = set()
        for url, page in pages.items():
            references = [attrs[attr] for tag, attr in (("a", "href"), ("img", "src"), ("link", "href"))
                          for attrs in page.attrs(tag) if attr in attrs]
            for img in page.attrs("img"):
                references += [variant.split()[0] for variant in img.get("srcset", "").split(",") if variant]
            for reference in references:
                dest = urlsplit(urljoin(ORIGIN + url, reference))
                if dest.netloc == urlsplit(ORIGIN).netloc:
                    targets.add((dest.path, dest.fragment))

        def verify_target(target):
            url, anchor = target
            if anchor:
                page = pages.get(url) or parse(url)
                assert anchor in page.ids(), target
            else:
                read(url)

        list(pool.map(verify_target, targets))
    print(f"{len(pages)} localized pages, {len(locations)} sitemap entries and {len(targets)} internal links/assets verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", help="Check a live deployment instead of repository files.")
    verify((parser.parse_args().base or "").rstrip("/"))
