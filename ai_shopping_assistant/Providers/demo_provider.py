# providers/demo_provider.py
import random
from .base import PriceProvider

class DemoProvider(PriceProvider):
    def get_prices(self, product):
        base = float(product["price"])
        return [
            {"store": "StoreA", "price": round(base * random.uniform(0.95, 1.05), 2), "url": product["url"]},
            {"store": "StoreB", "price": round(base * random.uniform(0.90, 1.08), 2), "url": product["url"]},
            {"store": "StoreC", "price": round(base * random.uniform(0.92, 1.06), 2), "url": product["url"]},
        ]
