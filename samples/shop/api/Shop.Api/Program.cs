using Shop.Api;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddSingleton<IShop>(_ => new SqlShop(
    builder.Configuration["DEV_DB_CONNECTION"] ?? throw new InvalidOperationException("DEV_DB_CONNECTION is not set")));
var app = builder.Build();

app.MapGet("/products", (IShop shop) => shop.ProductsAsync());
app.MapPost("/orders", async (OrderRequest order, IShop shop) =>
{
    if (order.Quantity <= 0)
    {
        return Results.BadRequest(new { error = "Quantity must be positive" });
    }
    var id = await shop.PlaceOrderAsync(order);
    return id is null
        ? Results.Conflict(new { error = "Unknown product, or not enough stock" })
        : Results.Created($"/orders/{id}", new { id });
});

app.Run();

public partial class Program;
