from .pricing import PriceRule, StandardPrice


class Order:
    def __init__(self, rule: PriceRule | None = None) -> None:
        self.rule = rule or StandardPrice()

    def checkout(self, price: int) -> int:
        return self.rule.total(price)
