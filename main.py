import argparse
import random
import time
import warnings

from scraper import config, debug, detail, listing, storage
from scraper.browser import BlockedError, make_browser

warnings.simplefilter(action="ignore", category=FutureWarning)


def read_urls(path):
    with open(path, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]


def run_url(holder, url, limit, no_detail, relist):
    slug = storage.slugify(url)
    print(f"==> {url}\n    klasör: output/{slug}")

    links = [] if relist else storage.load_links(slug)
    if not links:
        links = listing.collect_links(holder[0], url, max_links=limit)
        if not limit:  # limitli (kısmi) liste önbelleğe yazılmaz, sonraki tam çalıştırmayı bozar
            storage.save_links(slug, links)
    print(f"    {len(links)} link")
    if no_detail:
        return

    products = storage.load_products(slug)
    # Aynı ürün farklı sorgu parametresiyle gelebilir: id'ye göre tekilleştir.
    # Eksik alanlı kayıtlar yeniden denenir.
    unique = {detail.product_id(l): l for l in links}
    todo = [l for pid, l in unique.items() if pid not in products or products[pid].get("_incomplete")]
    if limit:
        todo = todo[:limit]
    print(f"    detay: {len(todo)} çekilecek, {len(unique) - len(todo)} atlandı")

    try:
        for n, link in enumerate(todo, 1):
            pid = detail.product_id(link)
            try:
                p, summary, html = detail.fetch(holder[0], link)
            except BlockedError:
                raise
            except Exception as e:
                path = debug.dump(f"{slug}_{pid}", "", {"url": link, "error": repr(e)})
                print(f"    [{n}/{len(todo)}] HATA {pid}: {e} -> {path}")
                try:  # tarayıcı çökmüş olabilir: yenile
                    holder[0].quit()
                except Exception:
                    pass
                holder[0] = make_browser()
                continue

            missing = summary["missing"]
            products[p.id] = {**p.to_dict(), "_incomplete": bool(missing)}
            if missing:
                path = debug.dump(f"{slug}_{pid}", html, summary)
                print(f"    [{n}/{len(todo)}] {pid} eksik={missing} -> {path}")
            else:
                print(f"    [{n}/{len(todo)}] {pid} {p.title[:50]} | {p.price}")

            if n % config.SAVE_EVERY == 0:
                storage.save_products(slug, products)
            if n % config.RESTART_BROWSER_EVERY == 0:
                holder[0].quit()
                holder[0] = make_browser()
            time.sleep(random.uniform(*config.DETAIL_DELAY))
    finally:
        storage.save_products(slug, products)
        print(f"    kaydedildi: {len(products)} ürün")


def main():
    ap = argparse.ArgumentParser(description="Trendyol ürün scraper")
    ap.add_argument("--urls", default="urls.txt", help="liste URL'leri dosyası")
    ap.add_argument("--url", action="append", help="tek URL (tekrarlanabilir)")
    ap.add_argument("--limit", type=int, help="URL başına en fazla N ürün")
    ap.add_argument("--no-detail", action="store_true", help="sadece linkleri topla")
    ap.add_argument("--relist", action="store_true", help="kayıtlı links.txt'i yok say, listeyi yeniden tara")
    args = ap.parse_args()

    urls = args.url or read_urls(args.urls)
    holder = [make_browser()]
    try:
        for url in urls:
            try:
                run_url(holder, url, args.limit, args.no_detail, args.relist)
            except BlockedError as e:
                print(f"    DURDU: {e}. Engel aşılmaya çalışılmaz.")
                break
            except Exception as e:
                print(f"    HATA: {url}: {e}")
    finally:
        holder[0].quit()


if __name__ == "__main__":
    main()
