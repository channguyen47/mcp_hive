from shop_report.database import read_orders
from shop_report.sales import by_product

for name, total in by_product(read_orders()).items():
    print(f"{total:>14,.0f}  {name}")
