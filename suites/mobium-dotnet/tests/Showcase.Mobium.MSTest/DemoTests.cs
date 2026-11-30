using Microsoft.VisualStudio.TestTools.UnitTesting;
using Mobium;

namespace Showcase.Mobium.MSTest;

[TestClass]
[TestCategory("demos")]
public sealed class DemoTests : MobiumTest
{
    [TestMethod]
    [DataRow("wrongpass", "Incorrect username or password.")]
    [DataRow(LoginScreen.Password, "Welcome, mobium!")]
    public void Sign_in_reports_its_outcome(string password, string expected) => Run(() =>
    {
        Assert.AreEqual(expected, Scenarios.SignIn(Device, password));
    }, password, expected);

    [TestMethod]
    public void Form_controls_report_their_state() => Run(() =>
    {
        var states = Scenarios.SetAndUnsetControls(Device);

        Assert.AreEqual(new Scenarios.FormStates(Scenarios.FormSet, Scenarios.FormUnset), states);
    });

    [TestMethod]
    public void Map_diff_reports_what_a_tap_changed() => Run(() =>
    {
        var changed = Scenarios.MapDiffAfterTicking(Device);

        Assert.IsTrue(changed.Any(c => c.IsTheTermsCheckbox),
            "the checkbox is not in map_diff: " + string.Join("; ", changed));
    });

    [TestMethod, TestCategory("dialogs")]
    public void Two_button_dialog_is_read_and_answered() => Run(() =>
    {
        var outcome = Scenarios.AnswerTwoButtonDialog(Device);

        StringAssert.StartsWith(outcome.TextWhileOpen, "Discard changes?");
        Assert.AreEqual("two-button: Discard", outcome.Outcome);
    });

    [TestMethod]
    public void Tap_scrolls_to_a_row_on_the_next_page() => Run(() =>
    {
        StringAssert.Contains(Scenarios.TapRowOnTheNextPage(Device), "tapped: Row 25");
    });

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
