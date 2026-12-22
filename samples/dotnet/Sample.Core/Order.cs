namespace Sample.Core;

public sealed class Order(IPriceRule rule)
{
    public int Checkout(int price) => rule.Total(price);
}
