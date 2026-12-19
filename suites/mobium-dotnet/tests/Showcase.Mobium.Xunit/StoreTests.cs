using Mobium;
using Xunit;

namespace Showcase.Mobium.Xunit;

[Trait("Category", "store")]
public sealed class StoreTests(DeviceFixture fixture) : MobiumTest(fixture)
{
    [Theory]
    [InlineData("EXPIRED20", "That code has expired.")]
    [InlineData("WELCOME10", "WELCOME10 applied: 10% off merchandise.")]
    public void Discount_code_reports_its_outcome(string code, string expected) => Run(() =>
    {
        Assert.Equal(expected, Scenarios.ApplyCode(Device, code));
    });

    [Fact]
    public void Address_form_says_what_is_missing() => Run(() =>
    {
        var errors = Scenarios.SubmitAnIncompleteAddress(Device);

        Assert.Equal(new Scenarios.AddressErrors(
            "Enter your name.", "Choose a state.", "Enter a 5-digit ZIP code."), errors);
    });

    [Fact]
    public void Map_diff_reports_the_chosen_size() => Run(() =>
    {
        var changed = Scenarios.MapDiffAfterChoosingSizeM(Device);

        Assert.Contains(changed, c => c.Locator == "testid=size_M");
    });

    [Fact, Trait("Category", "cart")]
    public void Removing_the_last_item_asks_first() => Run(() =>
    {
        Assert.StartsWith("Remove Wait For It Mug?", Scenarios.RemoveTheLastItem(Device));
    });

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
