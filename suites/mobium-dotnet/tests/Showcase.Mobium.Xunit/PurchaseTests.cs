using Xunit;

namespace Showcase.Mobium.Xunit;

public sealed class PurchaseTests(DeviceFixture fixture) : MobiumTest(fixture)
{
    [Fact]
    public void Two_tees_and_a_mug_are_bought_with_a_discount_code() => Run(() => Scenarios.BuyTwoTeesAndAMug(Device));
}
