using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace Showcase.Mobium.MSTest;

/// <summary>What a shopper meets around the purchase.</summary>
[TestClass]
public sealed class StoreTests : MobiumTest
{
    [TestMethod]
    public void An_unknown_discount_code_says_it_is_not_valid() => Run(() => StoreScenarios.UnknownCode(Device));

    [TestMethod]
    public void A_declined_card_says_so_and_keeps_the_cart() => Run(() => StoreScenarios.DeclinedCard(Device));

    [TestMethod]
    public void The_quantity_stops_at_10() => Run(() => StoreScenarios.QuantityLimit(Device));

    [TestMethod]
    public void Removing_the_last_item_empties_the_cart() => Run(() => StoreScenarios.LastItemRemoved(Device));

    [TestMethod]
    public void A_one_time_code_is_refused_on_a_second_order() => Run(() => StoreScenarios.CodeUsedOnce(Device));
}
