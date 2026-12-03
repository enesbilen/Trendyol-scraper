"""Ürün detay sayfası ayrıştırma.

Kaynak öncelik sırası: JSON-LD (Product/BreadcrumbList) -> sayfa içi state JSON -> CSS yedek.
Gerçek sayfa yapısı değişebilir; boş alan kalırsa debug.py ham HTML + özet yazar.
"""
import json
import re
import time
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from . import config
from .browser import check_blocked
from .models import Product

STATE_VARS = (
    "__PRODUCT_DETAIL_APP_INITIAL_STATE__",
    "__NEXT_DATA__",
    "__INITIAL_STATE__",
)


def product_id(url):
    m = re.search(r"-p-(\d+)", urlparse(url).path)
    return m.group(1) if m else url


def _to_float(v):
    try:
        return float(str(v).replace(",", "."))
    except (TypeError, ValueError):
        return None


def _jsonld_blocks(soup):
    blocks = []
    for tag in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            data = json.loads(tag.string or "")
        except (json.JSONDecodeError, TypeError):
            continue
        if isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            items = data.get("@graph", [data])
        else:
            items = []
        blocks.extend(x for x in items if isinstance(x, dict))
    return blocks


def _find_state(html):
    """Sayfa içindeki bilinen state değişkenlerini JSON olarak çıkarır."""
    found = {}
    dec = json.JSONDecoder()
    for name in STATE_VARS:
        idx = html.find(name)
        if idx < 0:
            continue
        brace = html.find("{", idx)
        if brace < 0:
            continue
        try:
            found[name], _ = dec.raw_decode(html[brace:])
        except (json.JSONDecodeError, ValueError):
            continue
    return found


def _dig(obj, *keys):
    for k in keys:
        if isinstance(obj, dict):
            obj = obj.get(k)
        else:
            return None
    return obj


def parse(html, url):
    """HTML'den Product ve debug özeti döndürür."""
    soup = BeautifulSoup(html, "html.parser")
    p = Product(id=product_id(url), url=url)
    ld = _jsonld_blocks(soup)
    state = _find_state(html)
    summary = {
        "url": url,
        "page_title": soup.title.string if soup.title else None,
        "jsonld_types": [b.get("@type") for b in ld],
        "state_vars": {k: list(v)[:25] if isinstance(v, dict) else type(v).__name__
                       for k, v in state.items()},
        "h1": [h.get_text(strip=True) for h in soup.find_all("h1")][:3],
        "sources": {},
    }

    # 1) JSON-LD
    for b in ld:
        t = b.get("@type")
        types = t if isinstance(t, list) else [t]
        if "Product" in types or "ProductGroup" in types:
            p.title = b.get("name") or p.title
            p.description = b.get("description") or p.description
            brand = b.get("brand")
            p.brand = (brand.get("name") if isinstance(brand, dict) else brand) or p.brand
            img = b.get("image")
            if isinstance(img, dict):  # ProductGroup: ImageObject {contentUrl: [...]}
                img = img.get("contentUrl")
            p.images = [img] if isinstance(img, str) else (img or p.images)
            offers = b.get("offers")
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            if isinstance(offers, dict):
                p.price = _to_float(offers.get("price") or offers.get("lowPrice"))
                p.currency = offers.get("priceCurrency") or p.currency
                seller = offers.get("seller")
                p.seller = (seller.get("name") if isinstance(seller, dict) else seller) or p.seller
            agg = b.get("aggregateRating")
            if isinstance(agg, dict):
                p.rating = _to_float(agg.get("ratingValue"))
                rc = agg.get("reviewCount") or agg.get("ratingCount")
                p.review_count = int(rc) if str(rc).isdigit() else None
            summary["sources"]["product"] = "jsonld"
        crumb = b if t == "BreadcrumbList" else b.get("breadcrumb")  # WebPage.breadcrumb
        if isinstance(crumb, dict) and crumb.get("itemListElement") and not p.category:
            names = [_dig(i, "item", "name") or i.get("name")
                     for i in crumb["itemListElement"] if isinstance(i, dict)]
            p.category = [n for n in names if isinstance(n, str) and n]
            summary["sources"]["category"] = "jsonld"

    # 2) State JSON (yedek): yaygın anahtar adlarını dener
    for name, data in state.items():
        prod = _dig(data, "product") or _dig(data, "props", "pageProps", "product")
        if isinstance(prod, dict):
            p.title = p.title or prod.get("name", "")
            p.description = p.description or prod.get("description", "")
            if not p.category:
                cat = _dig(prod, "category", "hierarchy") or prod.get("categoryHierarchy")
                if isinstance(cat, str):
                    p.category = [c.strip() for c in cat.split("/") if c.strip()]
                if p.category:
                    summary["sources"]["category"] = name

    # 2b) Sayfadaki gömülü fiyat nesnesi: indirimsiz fiyat
    wv = html.find('"winnerVariant"')
    if wv >= 0:
        m = re.search(r'"originalPrice":\{"value":([\d.]+)', html[wv:wv + 3000])
        if m:
            p.original_price = _to_float(m.group(1))
            summary["sources"]["original_price"] = "winnerVariant"

    # 3) CSS yedek
    if not p.title:
        h1 = soup.find("h1")
        if h1:
            p.title = h1.get_text(" ", strip=True)
            summary["sources"]["title"] = "h1"
    if not p.category:
        crumbs = [a.get_text(strip=True) for a in soup.select('[class*="breadcrumb"] a')]
        p.category = [c for c in crumbs if c]
        if p.category:
            summary["sources"]["category"] = "css"
    if not p.description:
        meta = soup.find("meta", attrs={"name": "description"})
        if meta and meta.get("content"):
            p.description = meta["content"]
            summary["sources"]["description"] = "meta"

    # Kategori temizliği: baştaki site adı ve sondaki ürün adı kategori değil.
    if p.category and p.category[0].lower() == "trendyol":
        p.category = p.category[1:]
    if p.category and p.title and (p.category[-1] == p.title or p.title.endswith(p.category[-1])):
        p.category = p.category[:-1]

    summary["missing"] = p.missing_fields()
    return p, summary


def fetch(browser, url):
    """Detay sayfasını açar; (Product, özet, ham html) döndürür."""
    browser.get(url)
    time.sleep(config.DETAIL_LOAD_WAIT)
    check_blocked(browser)
    html = browser.page_source
    p, summary = parse(html, url)
    return p, summary, html
