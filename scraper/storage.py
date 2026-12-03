import csv
import json
import re
from pathlib import Path

from . import config
from .models import Product

CSV_FIELDS = list(Product("", "").to_dict().keys())


def slugify(url):
    tail = url.split("trendyol.com/")[-1]
    return re.sub(r"[^a-zA-Z0-9]+", "_", tail).strip("_")[:80] or "page"


def out_dir(slug):
    d = Path(config.OUTPUT_DIR) / slug
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_links(slug, links):
    (out_dir(slug) / "links.txt").write_text("\n".join(links), encoding="utf-8")


def load_links(slug):
    f = out_dir(slug) / "links.txt"
    return f.read_text(encoding="utf-8").splitlines() if f.exists() else []


def load_products(slug):
    """Resume için: daha önce çekilmiş ürünler {id: dict}."""
    f = out_dir(slug) / "products.json"
    if not f.exists():
        return {}
    try:
        return {p["id"]: p for p in json.loads(f.read_text(encoding="utf-8"))}
    except (json.JSONDecodeError, KeyError):
        return {}


def save_products(slug, products):
    """products: {id: dict}. JSON ve CSV yazar."""
    d = out_dir(slug)
    rows = list(products.values())
    tmp = d / "products.json.tmp"  # atomik yazım: Ctrl+C dosyayı bozmasın
    tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(d / "products.json")
    with open(d / "products.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CSV_FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            r = dict(r)
            r["category"] = " > ".join(r.get("category") or [])
            r["images"] = " | ".join(r.get("images") or [])
            w.writerow(r)
