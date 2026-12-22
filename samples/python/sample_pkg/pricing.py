from abc import ABC, abstractmethod


class PriceRule(ABC):
    @abstractmethod
    def total(self, price: int) -> int:
        """Return the total in cents."""


class StandardPrice(PriceRule):
    def total(self, price: int) -> int:
        return price


class DiscountPrice(PriceRule):
    def total(self, price: int) -> int:
        return price * 9 // 10
