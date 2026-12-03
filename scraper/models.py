from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import List, Optional


@dataclass
class Product:
    id: str
    url: str
    title: str = ""
    brand: str = ""
    description: str = ""
    price: Optional[float] = None
    original_price: Optional[float] = None
    currency: str = ""
    category: List[str] = field(default_factory=list)
    images: List[str] = field(default_factory=list)
    rating: Optional[float] = None
    review_count: Optional[int] = None
    seller: str = ""
    scraped_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def to_dict(self):
        return asdict(self)

    def missing_fields(self):
        """Debug tetikleyicisi: boş kalan temel alanlar."""
        required = ("title", "price", "description", "category")
        return [f for f in required if not getattr(self, f)]
