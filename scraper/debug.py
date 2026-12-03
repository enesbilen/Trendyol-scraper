import json
from datetime import datetime

from . import config

_RUN = datetime.now().strftime("%Y%m%d_%H%M%S")


def run_dir():
    d = config.DEBUG_DIR / _RUN
    d.mkdir(parents=True, exist_ok=True)
    return d


def dump(name, html, summary):
    """Ham HTML + filtrelenmiş özet kaydeder. Özet dosyasının yolunu döndürür."""
    d = run_dir()
    (d / f"{name}.html").write_text(html or "", encoding="utf-8")
    (d / f"{name}.summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return d / f"{name}.summary.json"
