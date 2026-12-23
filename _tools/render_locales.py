#!/usr/bin/env python3
"""Render localized HTML and keep language alternates and sitemap in sync."""

import argparse
import json
import re
from html import escape
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = "https://calculatorone.debug-anywhere.com"
APP_ID = "6773389987"
CALCULATOR_CPP_ID = "1d3f1a4d-ecc1-4893-8f64-69b732425aab"
LIVE_CPP_ID = "1567bd72-09d2-46ec-8ae3-8d2e8888960e"
OFFLINE_CPP_ID = "719dbbf9-5b30-448e-9c52-6f6c23c82a60"
TOPIC_CAMPAIGNS = {
    "calculator-photo-vault": "privela-web-calculator",
    "import-live-photos": "privela-web-live",
    "transfer-private-vault": "privela-web-transfer",
    "hide-photos-and-videos": "privela-web-hide",
    "add-watermark-to-photos": "privela-web-watermark",
    "remove-photo-location": "privela-web-gps",
    "offline-photo-vault": "privela-web-offline",
}
CALCULATOR_LOCALES = {"en", "ja", "ar-SA", "ar-EG", "zh-Hant"}
CAMPAIGN_PROVIDER = "123939731"
CAMPAIGNS = {
    "ar-EG": "privela-web-eg",
    "ar-SA": "privela-web-sa",
    "ja": "privela-web-jp",
    "zh-Hant": "privela-web-tw",
}
RTL_LOCALES = {"ar-EG", "ar-SA"}
GUIDES = {
    "calculator-photo-vault": ("calculator-lock", 1565),
    "import-live-photos": ("live-photo", 1565),
    "transfer-private-vault": ("import-options", 1560),
    "hide-photos-and-videos": ("private-albums", 1560),
    "add-watermark-to-photos": ("watermark", 1560),
    "remove-photo-location": ("photo-detail", 1560),
    "offline-photo-vault": ("private-albums", 1560),
}
PAGES = ("", *GUIDES)
LOCALES = {
    "en": ("English", "EN", "us"),
    "zh-Hans": ("简体中文", "简中", ""),
    "zh-Hant": ("繁體中文", "繁中", "tw"),
    "ja": ("日本語", "日本語", "jp"),
    "ko": ("한국어", "한국어", "kr"),
    "es-MX": ("Español (México)", "ES", "mx"),
    "pt-BR": ("Português (Brasil)", "PT", "br"),
    "de-DE": ("Deutsch", "DE", "de"),
    "ar-SA": ("العربية (السعودية)", "العربية", "sa"),
    "ar-EG": ("العربية (مصر)", "العربية", "eg"),
    "ru": ("Русский", "RU", "ru"),
}


def path(locale, page=""):
    prefix = "" if locale == "en" else f"{locale.lower()}/"
    suffix = f"guides/{page}/" if page else ""
    return f"/{prefix}{suffix}"


def alternates(page):
    pairs = [(locale, path(locale, page)) for locale in LOCALES]
    pairs.append(("x-default", path("en", page)))
    return "\n".join(
        f'  <link rel="alternate" hreflang="{locale}" href="{ORIGIN}{url}">'
        for locale, url in pairs
    )


def language_links(locale, page):
    links = []
    for alternate, (label, _, _) in LOCALES.items():
        current = ' aria-current="page"' if alternate == locale else ""
        links.append(
            f'<a href="{path(alternate, page)}" lang="{alternate}" hreflang="{alternate}"{current}>'
            f'<bdi>{escape(label)}</bdi></a>'
        )
    return "".join(links)


def picker(locale, page, label):
    _, short, _ = LOCALES[locale]
    return (
        f'<details class="locale-picker"><summary aria-label="{escape(label)}: {escape(LOCALES[locale][0])}">'
        f'<bdi>{escape(short)}</bdi></summary><nav class="language-links" aria-label="{escape(label)}">'
        f'{language_links(locale, page)}</nav></details>'
    )


def store_url(locale, page):
    _, _, country = LOCALES[locale]
    region = f"/{country}" if country else ""
    url = f"https://apps.apple.com{region}/app/id{APP_ID}"
    campaign = TOPIC_CAMPAIGNS[page] if page else CAMPAIGNS.get(locale, "privela-web-home")
    parameters = {"pt": CAMPAIGN_PROVIDER, "ct": campaign, "mt": "8"}
    if page in ("", "calculator-photo-vault") and locale in CALCULATOR_LOCALES:
        parameters["ppid"] = CALCULATOR_CPP_ID
    elif locale == "en" and page == "import-live-photos":
        parameters["ppid"] = LIVE_CPP_ID
    elif locale == "en" and page in {"transfer-private-vault", "hide-photos-and-videos", "offline-photo-vault"}:
        parameters["ppid"] = OFFLINE_CPP_ID
    return f"{url}?{urlencode(parameters)}"


def store_link(locale, page, common):
    url = escape(store_url(locale, page), quote=True)
    return f'<a class="button primary store-button" href="{url}">{escape(common["download"])}</a>'


def store_note(data):
    note = data["home"].get("store_note")
    return f'<p class="store-note">{escape(note)}</p>' if note else ""


def image(asset, height, sizes, alt, *, locale=None, priority=False):
    screenshot_locale = "ar-SA" if locale == "ar-EG" else locale
    if screenshot_locale in {"ar-SA", "ja"} and asset in {"calculator-lock", "private-albums"}:
        asset = f"{asset}-{screenshot_locale.lower()}"
        height = 1560
    if asset == "watermark":
        asset = f"watermark-{screenshot_locale.lower()}"
        height = 1560
    if asset == "photo-detail" and screenshot_locale == "ar-SA":
        asset = "photo-detail-ar-sa"
        height = 1560
    loading = 'fetchpriority="high"' if priority else 'loading="lazy"'
    return (
        f'<img src="/assets/seo/{asset}-360.jpg" srcset="/assets/seo/{asset}-360.jpg 360w, '
        f'/assets/seo/{asset}-720.jpg 720w" sizes="{sizes}" width="720" height="{height}" '
        f'alt="{escape(alt)}" decoding="async" {loading}>'
    )


def common_footer(common):
    return f"""<footer class="site-footer"><div class="footer-row shell">
  <span>© 2026 Privela</span>
  <div class="footer-links"><a href="/privacy.html" hreflang="en">{escape(common["privacy"])}</a><a href="/terms.html" hreflang="en">{escape(common["terms"])}</a><a href="/support.html" hreflang="en">{escape(common["support"])}</a></div>
</div></footer>"""


def structured_data(locale, page, title, description):
    url = ORIGIN + path(locale, page)
    fields = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": title, "description": description,
         "inLanguage": locale, "mainEntityOfPage": url,
         "author": {"@type": "Organization", "name": "Privela", "url": ORIGIN + "/"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Privela", "item": ORIGIN + path(locale)},
            {"@type": "ListItem", "position": 2, "name": title, "item": url}]}]}
    return '  <script type="application/ld+json">' + json.dumps(fields, ensure_ascii=False).replace("<", "\\u003c") + '</script>\n'


def document(locale, page, data, title, description, body):
    common = data["common"]
    canonical = ORIGIN + path(locale, page)
    schema = structured_data(locale, page, title, description) if page else ""
    title = escape(f"{title} | Privela")
    description = escape(description)
    direction = ' dir="rtl"' if locale in RTL_LOCALES else ""
    guides = path(locale) + "#guides"
    return f"""<!doctype html>
<html lang="{locale}"{direction}>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{description}">
  <title>{title}</title>
  <link rel="canonical" href="{canonical}">
{alternates(page)}
  <meta property="og:type" content="{'article' if page else 'website'}">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{description}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{ORIGIN}/assets/app-icon.png">
  <meta name="apple-itunes-app" content="app-id={APP_ID}">
  <link rel="icon" href="/assets/seo/icon.png">
  <link rel="stylesheet" href="/styles.css">
{schema}</head>
<body>
<header class="site-header"><div class="nav shell">
  <a class="brand" href="{path(locale)}"><img src="/assets/seo/icon.png" width="34" height="34" alt="">Privela</a>
  <div class="nav-actions">
    <nav class="guide-nav"><a href="{guides}">{escape(common["guides"])}</a><a href="/support.html" hreflang="en">{escape(common["support"])}</a></nav>
    {picker(locale, page, common["language"])}
  </div>
</div></header>
{body}
{common_footer(common)}
</body>
</html>
"""


def home(locale, data):
    copy = data["home"]
    common = data["common"]
    sizes = "(max-width: 560px) 43vw, 280px"
    calculator = image("calculator-lock", 1565, sizes, data["guides"][PAGES[1]]["caption"], locale=locale, priority=True)
    albums = image("private-albums", 1560, sizes, copy["gallery_alt"], locale=locale)
    cards = "\n".join(
        f'      <a href="{path(locale, key)}"><strong>{escape(guide["label"])}</strong>'
        f'<span>{escape(guide["lead"])}</span></a>'
        for key, guide in data["guides"].items()
    )
    note = store_note(data)
    availability = f"\n      {note}" if note else ""
    body = f"""<main class="localized-home">
  <section class="hero"><div class="hero-grid shell">
    <div class="hero-text">
      <h1>{escape(copy["title"])}</h1>
      <p class="hero-copy">{escape(copy["description"])}</p>
      <div class="actions">{store_link(locale, "", common)}<a class="button" href="{path(locale, PAGES[1])}">{escape(copy["calculator_cta"])}</a></div>{availability}
    </div>
    <div class="hero-visual"><figure class="phone one">{calculator}</figure><figure class="phone two">{albums}</figure></div>
  </div></section>
  <section class="band white" id="guides"><div class="shell">
    <div class="section-head"><h2>{escape(common["guides"])}</h2><p>{escape(copy["summary"])}</p></div>
    <div class="guide-grid">
{cards}
    </div>
  </div></section>
</main>"""
    return document(locale, "", data, copy["title"], copy["description"], body)


def guide_page(locale, key, data):
    guide = data["guides"][key]
    common = data["common"]
    asset, height = GUIDES[key]
    sections = []
    for heading, content in guide["sections"]:
        if isinstance(content, list):
            block = "<ol>" + "".join(f"<li>{escape(step)}</li>" for step in content) + "</ol>"
        else:
            block = f"<p>{escape(content)}</p>"
        sections.append(f"      <h2>{escape(heading)}</h2>{block}")
    if key == "transfer-private-vault":
        sections.append(f'      <p><a href="/support.html#transfer" hreflang="en">{escape(common["backup"])}</a></p>')
    related = "".join(
        f'<a href="{path(locale, other)}">{escape(article["label"])}</a>'
        for other, article in data["guides"].items() if other != key
    )
    photo = image(asset, height, "(max-width: 560px) 66vw, 270px", guide["caption"], locale=locale, priority=True)
    section_html = "\n".join(sections)
    body = f"""<main class="guide shell">
<article>
  <header class="guide-heading"><p class="eyebrow">{escape(common["guides"])}</p><h1>{escape(guide["title"])}</h1><p class="guide-lead">{escape(guide["lead"])}</p></header>
  <div class="guide-body">
    <div>
{section_html}
      <div class="guide-download">{store_link(locale, key, common)}{store_note(data)}</div>
      <nav class="guide-read" aria-label="{escape(common["guides"])}">{related}</nav>
    </div>
    <figure class="guide-figure">{photo}<figcaption>{escape(guide["caption"])}</figcaption></figure>
  </div>
</article>
</main>"""
    return document(locale, key, data, guide["title"], guide["lead"], body)


def english_metadata(page, source, data):
    """Refresh only the shared navigation and SEO blocks in the English pages."""
    source, count = re.subn(
        r'(  <link rel="canonical"[^\n]+>\n)(?:  <link rel="alternate"[^\n]+>\n)*',
        lambda match: match[1] + alternates(page) + "\n",
        source,
    )
    if count != 1:
        raise ValueError(f"Expected one canonical tag in {path('en', page)}")
    source = re.sub(r'<div class="nav-actions">(<div class="(?:links|guide-nav)">.*?</div>)'
                    r'<details class="locale-picker">.*?</details></div>', r'\1', source, count=1)
    source = re.sub(r'<details class="locale-picker">.*?</details>', "", source, count=1)
    source, count = re.subn(r'(<div class="(?:links|guide-nav)">.*?</div>)(\s*</nav>\s*</header>)',
                            lambda match: f'<div class="nav-actions">{match[1]}{picker("en", page, "Language")}</div>{match[2]}',
                            source, count=1)
    if count != 1:
        raise ValueError(f"Cannot locate English header in {path('en', page)}")
    if page:
        source = source.replace('class="guide-nav"><a href="/guides/calculator-photo-vault/">',
                                'class="guide-nav"><a href="/#guides">')
    # The English home and original three guides keep their hand-written content.
    source = re.sub(r'href="https://apps\.apple\.com/[^" ]*id6773389987[^" ]*"',
                    f'href="{escape(store_url("en", page), quote=True)}"', source)
    if page:
        related = "".join(f'<a href="{path("en", key)}">{escape(guide["label"])}</a>'
                          for key, guide in data["guides"].items() if key != page)
        source = re.sub(r'<nav class="guide-read"[^>]*>.*?</nav>',
                        f'<nav class="guide-read" aria-label="Guides">{related}</nav>', source, flags=re.S)
        title = re.search(r'<h1>(.*?)</h1>', source, re.S)[1]
        description = re.search(r'<meta name="description" content="([^"]*)">', source)[1]
        source = re.sub(r'  <script type="application/ld\+json">[^\n]*</script>\n', '', source)
        source = source.replace('</head>', structured_data("en", page, title, description) + '</head>', 1)
    else:
        cards = "\n".join(f'        <a href="{path("en", key)}"><strong>{escape(guide["label"])}</strong><span>{escape(guide["lead"])}</span></a>'
                          for key, guide in data["guides"].items())
        source = re.sub(r'(<div class="guide-grid">).*?(</div>)',
                        lambda match: match[1] + "\n" + cards + "\n      " + match[2], source, count=1, flags=re.S)
    return source


def render():
    outputs = {}
    for locale in LOCALES:
        # 埃及和沙特共用标准阿语文案，网址与下载归因按地区拆开。
        content_locale = "ar-SA" if locale == "ar-EG" else locale
        data = json.loads((ROOT / "_locales" / f"{content_locale}.json").read_text())
        if tuple(data["guides"]) != tuple(GUIDES):
            raise ValueError(f"{locale} must contain all guides in order")
        for page in PAGES:
            destination = ROOT / path(locale, page).lstrip("/") / "index.html"
            if locale == "en" and page in ("", "calculator-photo-vault", "import-live-photos", "transfer-private-vault"):
                output = english_metadata(page, destination.read_text(), data)
            else:
                output = guide_page(locale, page, data) if page else home(locale, data)
            outputs[destination] = output
    urls = [path(locale, page) for locale in LOCALES for page in PAGES]
    urls += ["/support.html", "/privacy.html", "/terms.html"]
    entries = "\n".join(f"  <url><loc>{ORIGIN}{url}</loc></url>" for url in urls)
    outputs[ROOT / "sitemap.xml"] = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'{entries}\n</urlset>\n'
    )
    return outputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check that current files were generated from the locale data.")
    args = parser.parse_args()
    outdated = []
    for filename, content in render().items():
        if filename.exists() and filename.read_text() == content:
            continue
        if args.check:
            outdated.append(str(filename.relative_to(ROOT)))
        else:
            filename.parent.mkdir(parents=True, exist_ok=True)
            filename.write_text(content)
    if outdated:
        parser.exit(1, "Outdated localized files:\n" + "\n".join(outdated) + "\n")


if __name__ == "__main__":
    main()
