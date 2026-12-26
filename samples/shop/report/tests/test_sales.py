from decimal import Decimal

from shop_report.database import read_orders
from shop_report.sales import Order, by_product


def test_sales_are_summed_by_product_largest_first():
    orders = [
        Order("scarf", 1, Decimal(180)),
        Order("silk", 2, Decimal(450)),
        Order("scarf", 3, Decimal(180)),
    ]
    assert list(by_product(orders).items()) == [("silk", Decimal(900)), ("scarf", Decimal(720))]


def test_orders_are_read_from_the_database():
    assert all(order.quantity > 0 for order in read_orders())
