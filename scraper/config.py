import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "output"
DEBUG_DIR = ROOT / "debug"

HEADLESS = os.environ.get("HEADLESS", "1") != "0"

# Liste sayfası
SCROLL_WAIT = 0.4        # her kaydırma sonrası bekleme (sn)
SCROLL_PATIENCE = 6      # üst üste kaç turda yeni link gelmezse dur
MAX_SCROLL_ROUNDS = 2000
LISTING_LINK_SELECTOR = 'a[href*="-p-"]'

# Detay sayfası
DETAIL_DELAY = (1.0, 2.5)   # istekler arası rastgele bekleme aralığı (sn)
DETAIL_LOAD_WAIT = 2.0
RESTART_BROWSER_EVERY = 100  # her N üründe tarayıcıyı yenile
SAVE_EVERY = 10

BLOCK_TITLES = ("attention required", "just a moment", "access denied")
