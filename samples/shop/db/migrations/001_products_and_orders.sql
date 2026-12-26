create table dbo.products (
    id int identity primary key,
    name nvarchar(100) not null unique,
    price decimal(12, 2) not null check (price >= 0),
    stock int not null check (stock >= 0)
);
create table dbo.orders (
    id int identity primary key,
    product_id int not null references dbo.products (id),
    quantity int not null check (quantity > 0),
    unit_price decimal(12, 2) not null,
    ordered_at datetime2 not null default sysutcdatetime()
);
go
create procedure dbo.place_order @product_id int, @quantity int as
begin
    set nocount on;
    set xact_abort on;
    begin transaction;
    update dbo.products set stock = stock - @quantity where id = @product_id and stock >= @quantity;
    if @@rowcount = 0
    begin
        rollback;
        throw 50001, 'Unknown product, or not enough stock', 1;
    end;
    insert dbo.orders (product_id, quantity, unit_price)
    output inserted.id
    select id, @quantity, price from dbo.products where id = @product_id;
    commit;
end;
go
