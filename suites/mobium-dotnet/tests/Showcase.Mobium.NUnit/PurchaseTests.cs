using NUnit.Framework;

namespace Showcase.Mobium.NUnit;

public sealed class PurchaseTests : MobiumTest
{
    [Test]
    public void Two_tees_and_a_mug_are_bought_with_a_discount_code() => Scenarios.BuyTwoTeesAndAMug(Device);
}
