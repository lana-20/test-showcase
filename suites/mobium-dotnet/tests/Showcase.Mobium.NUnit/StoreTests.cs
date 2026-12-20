using Mobium;
using NUnit.Framework;

namespace Showcase.Mobium.NUnit;

[Category("store")]
public sealed class StoreTests : MobiumTest
{
    [Test]
    public void A_product_below_the_fold_is_scrolled_to() => Scenarios.ScrollToAProductBelowTheFold(Device);

    [Test]
    public void Refused_code_says_why_and_takes_nothing_off() => Scenarios.ApplyARefusedCode(Device);

    [Test]
    public void Address_form_says_what_is_missing() => Scenarios.SubmitAnIncompleteAddress(Device);

    [Test]
    public void Map_diff_reports_the_chosen_size()
    {
        var changed = Scenarios.MapDiffAfterChoosingSizeM(Device);

        Assert.That(changed, Has.Some.Matches<Scenarios.Change>(c => c.Locator == "testid=size_M"), "size M is not in map_diff");
    }

    [Test, Category("cart")]
    public void Removing_the_last_item_asks_first() => Scenarios.RemoveTheLastItem(Device);

    [Test, Category("smoke")]
    public void Purchase_is_made_end_to_end() => Scenarios.BuyTwoTeesAndAMug(Device);

    [Test, Category("errors")]
    public void Missing_element_is_refused_with_a_named_error()
    {
        var error = Assert.Throws<NoSuchElementException>(() => Scenarios.TapMissingElement(Device));

        Assert.That(error, Is.InstanceOf<MobiumException>());
        Assert.That(error!.Message, Does.Contain("noSuchButton"));
    }

    [Test, Category("smoke")]
    public void Screenshot_is_a_PNG()
    {
        var png = Scenarios.Screenshot(Device);

        Assert.That(png.Take(8), Is.EqualTo(Scenarios.PngSignature));
    }
}
