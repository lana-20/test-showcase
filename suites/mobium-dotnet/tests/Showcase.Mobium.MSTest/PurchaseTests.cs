using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace Showcase.Mobium.MSTest;

[TestClass]
public sealed class PurchaseTests : MobiumTest
{
    [TestMethod]
    public void Two_tees_and_a_mug_are_bought_with_a_discount_code() => Run(() => Scenarios.BuyTwoTeesAndAMug(Device));
}
