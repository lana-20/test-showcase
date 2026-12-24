using NUnit.Framework;

namespace Showcase.Mobium.NUnit;

/// <summary>
/// What a shopper meets around the purchase. On CI, the suite's second shard, with a
/// job and an emulator of its own.
/// </summary>
public sealed class StoreTests : MobiumTest
{
    [Test]
    public void An_unknown_discount_code_says_it_is_not_valid() => StoreScenarios.UnknownCode(Device);

    [Test]
    public void A_declined_card_says_so_and_keeps_the_cart() => StoreScenarios.DeclinedCard(Device);

    [Test]
    public void The_quantity_stops_at_10() => StoreScenarios.QuantityLimit(Device);

    [Test]
    public void Removing_the_last_item_empties_the_cart() => StoreScenarios.LastItemRemoved(Device);

    [Test]
    public void A_one_time_code_is_refused_on_a_second_order() => StoreScenarios.CodeUsedOnce(Device);
}
