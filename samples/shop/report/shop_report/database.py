import os

import pymssql

from shop_report.sales import Order


def read_orders() -> list[Order]:
    """Every order in the development database."""
    with (
        pymssql.connect(
            server="127.0.0.1",
            user=os.environ["SQLCMDUSER"],
            password=os.environ["SQLCMDPASSWORD"],
            database=os.environ["DEV_DB_NAME"],
        ) as connection,
        connection.cursor() as cursor,
    ):
        cursor.execute(
            "select p.name, o.quantity, o.unit_price from dbo.orders o "
            "join dbo.products p on p.id = o.product_id"
        )
        return [Order(*row) for row in cursor.fetchall()]
