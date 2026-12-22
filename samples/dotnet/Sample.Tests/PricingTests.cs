using Sample.Core;
using Xunit;

namespace Sample.Tests;

public class PricingTests
{
    [Fact]
    public void StandardTotal() => Assert.Equal(1000, new Order(new StandardPrice()).Checkout(1000));

    [Fact]
    public void DiscountTotal() => Assert.Equal(900, new Order(new DiscountPrice()).Checkout(1000));
}
