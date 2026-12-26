using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.Data.SqlClient;
using Shop.Api;
using Xunit;

namespace Shop.Tests;

/// <summary>The API over the development database. Each test makes its own product.</summary>
public class ApiTests(WebApplicationFactory<Program> factory) : IClassFixture<WebApplicationFactory<Program>>
{
    private readonly HttpClient _client = factory.CreateClient();

    private static async Task<int> NewProductAsync(int stock)
    {
        await using var connection = new SqlConnection(Environment.GetEnvironmentVariable("DEV_DB_CONNECTION"));
        await connection.OpenAsync();
        await using var command = new SqlCommand(
            "insert dbo.products (name, price, stock) output inserted.id values (@name, 10, @stock)", connection);
        command.Parameters.AddWithValue("@name", $"Test {Guid.NewGuid()}");
        command.Parameters.AddWithValue("@stock", stock);
        return (int)(await command.ExecuteScalarAsync())!;
    }

    private async Task<int> StockAsync(int id) =>
        (await _client.GetFromJsonAsync<List<Product>>("/products"))!.Single(p => p.Id == id).Stock;

    [Fact]
    public async Task An_order_takes_from_the_stock()
    {
        var id = await NewProductAsync(stock: 5);
        var answer = await _client.PostAsJsonAsync("/orders", new OrderRequest(id, 2));
        Assert.Equal(HttpStatusCode.Created, answer.StatusCode);
        Assert.Equal(3, await StockAsync(id));
    }

    [Fact]
    public async Task An_order_beyond_the_stock_changes_nothing()
    {
        var id = await NewProductAsync(stock: 1);
        var answer = await _client.PostAsJsonAsync("/orders", new OrderRequest(id, 2));
        Assert.Equal(HttpStatusCode.Conflict, answer.StatusCode);
        Assert.Equal(1, await StockAsync(id));
    }

    [Theory]
    [InlineData(0)]
    [InlineData(-1)]
    public async Task A_quantity_must_be_positive(int quantity)
    {
        var answer = await _client.PostAsJsonAsync("/orders", new OrderRequest(1, quantity));
        Assert.Equal(HttpStatusCode.BadRequest, answer.StatusCode);
    }
}
