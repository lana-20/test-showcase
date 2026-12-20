using Microsoft.VisualStudio.TestTools.UnitTesting;
using Mobium;

namespace Showcase.Mobium.MSTest;

[TestClass]
[TestCategory("store")]
public sealed class StoreTests : MobiumTest
{
    [TestMethod]
    public void A_product_below_the_fold_is_scrolled_to() => Run(() => Scenarios.ScrollToAProductBelowTheFold(Device));

    [TestMethod]
    public void Refused_code_says_why_and_takes_nothing_off() => Run(() => Scenarios.ApplyARefusedCode(Device));

    [TestMethod]
    public void Address_form_says_what_is_missing() => Run(() => Scenarios.SubmitAnIncompleteAddress(Device));

    [TestMethod]
    public void Map_diff_reports_the_chosen_size() => Run(() =>
    {
        var changed = Scenarios.MapDiffAfterChoosingSizeM(Device);

        Assert.IsTrue(changed.Any(c => c.Locator == "testid=size_M"),
            "size M is not in map_diff: " + string.Join("; ", changed));
    });

    [TestMethod, TestCategory("cart")]
    public void Removing_the_last_item_asks_first() => Run(() => Scenarios.RemoveTheLastItem(Device));

    [TestMethod, TestCategory("smoke")]
    public void Purchase_is_made_end_to_end() => Run(() => Scenarios.BuyTwoTeesAndAMug(Device));

    [TestMethod, TestCategory("errors")]
    public void Missing_element_is_refused_with_a_named_error() => Run(() =>
    {
        var error = Assert.ThrowsExactly<NoSuchElementException>(() => Scenarios.TapMissingElement(Device));

        Assert.IsInstanceOfType<MobiumException>(error);
        StringAssert.Contains(error.Message, "noSuchButton");
    });

    [TestMethod, TestCategory("smoke")]
    public void Screenshot_is_a_PNG() => Run(() =>
    {
        var png = Scenarios.Screenshot(Device);

        CollectionAssert.AreEqual(Scenarios.PngSignature, png.Take(8).ToArray());
    });
}
