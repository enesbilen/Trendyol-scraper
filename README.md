# Trendyol Scraper

Selenium ile Trendyol liste sayfalarından ürün linklerini toplar, her ürünün detay sayfasından başlık, marka, açıklama, fiyat, kategori, görseller, puan ve satıcı bilgisini çıkarır.

## Kurulum
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Kullanım
```bash
# urls.txt içindeki tüm listeleri tara
python main.py

# tek URL, 5 ürünle dene (görünür Chrome)
HEADLESS=0 python main.py --url "https://www.trendyol.com/cok-satanlar?type=bestSeller&webGenderId=1" --limit 5

# sadece linkleri topla
python main.py --no-detail
```

Çıktı: `output/<sayfa>/products.json`, `products.csv`, `links.txt`.
Alan boş kalırsa `debug/<tarih>/` altına ham HTML ve özet yazılır.
Yarıda kesilirse tekrar çalıştırınca kaldığı yerden devam eder.

## Yapı
`scraper/` altında: `browser`, `listing`, `detail`, `models`, `storage`, `debug`, `config`.
