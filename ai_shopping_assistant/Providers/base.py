# providers/base.py
from abc import ABC, abstractmethod

class PriceProvider(ABC):
    @abstractmethod
    def get_prices(self, product):
        """
        return list [{store, price, url}]
        """
        pass
