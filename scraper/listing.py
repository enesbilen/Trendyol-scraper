import time

from . import config
from .browser import check_blocked

_LINK_JS = """
return Array.from(document.querySelectorAll(arguments[0]))
    .map(a => a.href).filter(Boolean);
"""


def _collect(browser, selector):
    return list(dict.fromkeys(browser.execute_script(_LINK_JS, selector)))


def collect_links(browser, url, selector=None, max_links=None):
    """Liste sayfasını kaydırıp ürün linklerini toplar (tekilleştirilmiş)."""
    selector = selector or config.LISTING_LINK_SELECTOR
    browser.get(url)
    time.sleep(3)
    check_blocked(browser)

    found, stale = [], 0
    for i in range(1, config.MAX_SCROLL_ROUNDS + 1):
        browser.execute_script("window.scrollBy(0, window.innerHeight);")
        time.sleep(config.SCROLL_WAIT)

        now = _collect(browser, selector)
        if len(now) > len(found):
            found, stale = now, 0
            print(f"  [{i}] {len(found)} link")
        else:
            stale += 1
            at_bottom = browser.execute_script(
                "return window.innerHeight + window.scrollY >= document.body.scrollHeight - 5;")
            if at_bottom:
                time.sleep(1.0)
            if stale >= config.SCROLL_PATIENCE:
                break
        if max_links and len(found) >= max_links:
            found = found[:max_links]
            break
    return found
