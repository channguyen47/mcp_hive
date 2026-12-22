using Sample.Core;

Console.WriteLine($"Discounted total: {new Order(new DiscountPrice()).Checkout(1000)}");
