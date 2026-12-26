insert dbo.products (name, price, stock) values
    (N'Lụa tơ tằm', 450000, 20), (N'Áo dài', 1250000, 5), (N'Khăn choàng', 180000, 40);
insert dbo.orders (product_id, quantity, unit_price)
select id, 2, price from dbo.products where name in (N'Lụa tơ tằm', N'Khăn choàng');
