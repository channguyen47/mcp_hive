namespace Sample.Core;

public interface IPriceRule
{
    int Total(int price);
}

public sealed class StandardPrice : IPriceRule
{
    public int Total(int price) => price;
}

public sealed class DiscountPrice : IPriceRule
{
    // Deliberate bug for the edit-and-test smoke test.
    public int Total(int price) => price;
}
