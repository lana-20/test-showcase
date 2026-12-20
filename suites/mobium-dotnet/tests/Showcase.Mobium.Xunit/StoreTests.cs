using Mobium;
using Xunit;

namespace Showcase.Mobium.Xunit;

[Trait("Category", "store")]
public sealed class StoreTests(DeviceFixture fixture) : MobiumTest(fixture)
{
    [Fact]
    public void A_product_below_the_fold_is_scrolled_to() => Run(() => Scenarios.ScrollToAProductBelowTheFold(Device));

    [Fact]
    public void Refused_code_says_why_and_takes_nothing_off() => Run(() => Scenarios.ApplyARefusedCode(Device));

    [Fact]
    public void Address_form_says_what_is_missing() => Run(() => Scenarios.SubmitAnIncompleteAddress(Device));

    [Fact]
    public void Map_diff_reports_the_chosen_size() => Run(() =>
    {
        var changed = Scenarios.MapDiffAfterChoosingSizeM(Device);

        Assert.Contains(changed, c => c.Locator == "testid=size_M");
    });

    [Fact, Trait("Category", "cart")]
    public void Removing_the_last_item_asks_first() => Run(() => Scenarios.RemoveTheLastItem(Device));

    [Fact, Trait("Category", "smoke")]
    public void Purchase_is_made_end_to_end() => Run(() => Scenarios.BuyTwoTeesAndAMug(Device));

    [Fact, Trait("Category", "errors")]
    public void Missing_element_is_refused_with_a_named_error() => Run(() =>
    {
        var error = Assert.Throws<NoSuchElementException>(() => Scenarios.TapMissingElement(Device));

        Assert.IsAssignableFrom<MobiumException>(error);
        Assert.Contains("noSuchButton", error.Message);
    });

    [Fact, Trait("Category", "smoke")]
    public void Screenshot_is_a_PNG() => Run(() =>
    {
        var png = Scenarios.Screenshot(Device);

        Assert.Equal(Scenarios.PngSignature, png.Take(8));
    });
}
