using System.Data;
using Microsoft.Data.SqlClient;

namespace Shop.Api;

public record Product(int Id, string Name, decimal Price, int Stock);

public record OrderRequest(int ProductId, int Quantity);

public interface IShop
{
    Task<IReadOnlyList<Product>> ProductsAsync();

    /// <summary>The new order's id, or null when the product is unknown or out of stock.</summary>
    Task<int?> PlaceOrderAsync(OrderRequest order);
}

public class SqlShop(string connectionString) : IShop
{
    private const int RefusedByProcedure = 50001;

    public async Task<IReadOnlyList<Product>> ProductsAsync()
    {
        await using var connection = new SqlConnection(connectionString);
        await connection.OpenAsync();
        await using var command = new SqlCommand("select id, name, price, stock from dbo.products order by name", connection);
        await using var reader = await command.ExecuteReaderAsync();
        var products = new List<Product>();
        while (await reader.ReadAsync())
        {
            products.Add(new Product(reader.GetInt32(0), reader.GetString(1), reader.GetDecimal(2), reader.GetInt32(3)));
        }
        return products;
    }

    public async Task<int?> PlaceOrderAsync(OrderRequest order)
    {
        await using var connection = new SqlConnection(connectionString);
        await connection.OpenAsync();
        await using var command = new SqlCommand("dbo.place_order", connection) { CommandType = CommandType.StoredProcedure };
        command.Parameters.AddWithValue("@product_id", order.ProductId);
        command.Parameters.AddWithValue("@quantity", order.Quantity);
        try
        {
            return (int?)await command.ExecuteScalarAsync();
        }
        catch (SqlException e) when (e.Number == RefusedByProcedure)
        {
            return null;
        }
    }
}
