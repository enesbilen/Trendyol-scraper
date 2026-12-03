from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

from . import config


class BlockedError(RuntimeError):
    """Sayfa bot/captcha engeli döndürdü. Aşmaya çalışılmaz, tarama durur."""


def make_browser(headless=None):
    if headless is None:
        headless = config.HEADLESS
    option = Options()
    option.add_argument("--disable-infobars")
    option.add_argument("--disable-extensions")
    option.add_argument("--window-size=1400,1000")
    if headless:
        option.add_argument("--headless")
    return webdriver.Chrome(
        service=Service(ChromeDriverManager().install()), options=option)


def check_blocked(browser):
    title = (browser.title or "").lower()
    if any(t in title for t in config.BLOCK_TITLES):
        raise BlockedError(f"Engel sayfası: {browser.title!r}")
