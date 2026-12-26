from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Order:
    product: str
    quantity: int
    unit_price: Decimal


def by_product(orders: Iterable[Order]) -> dict[str, Decimal]:
    """Each product's sales, the largest first."""
    totals: dict[str, Decimal] = {}
    for order in orders:
        totals[order.product] = totals.get(order.product, Decimal(0)) + order.quantity * order.unit_price
    return dict(sorted(totals.items(), key=lambda item: -item[1]))
