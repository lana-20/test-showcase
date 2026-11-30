using Mobium;
using Xunit;

namespace Showcase.Mobium.Xunit;

[Trait("Category", "demos")]
public sealed class DemoTests(DeviceFixture fixture) : MobiumTest(fixture)
{
    [Theory]
    [InlineData("wrongpass", "Incorrect username or password.")]
    [InlineData(LoginScreen.Password, "Welcome, mobium!")]
    public void Sign_in_reports_its_outcome(string password, string expected) => Run(() =>
    {
        Assert.Equal(expected, Scenarios.SignIn(Device, password));
    });

    [Fact]
    public void Form_controls_report_their_state() => Run(() =>
    {
        var states = Scenarios.SetAndUnsetControls(Device);

        Assert.Equal(new Scenarios.FormStates(Scenarios.FormSet, Scenarios.FormUnset), states);
    });

    [Fact]
    public void Map_diff_reports_what_a_tap_changed() => Run(() =>
    {
        var changed = Scenarios.MapDiffAfterTicking(Device);

        Assert.Contains(changed, c => c.IsTheTermsCheckbox);
    });

    [Fact, Trait("Category", "dialogs")]
    public void Two_button_dialog_is_read_and_answered() => Run(() =>
    {
        var outcome = Scenarios.AnswerTwoButtonDialog(Device);

        Assert.StartsWith("Discard changes?", outcome.TextWhileOpen);
        Assert.Equal("two-button: Discard", outcome.Outcome);
    });

    [Fact]
    public void Tap_scrolls_to_a_row_on_the_next_page() => Run(() =>
    {
        Assert.Contains("tapped: Row 25", Scenarios.TapRowOnTheNextPage(Device));
    });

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
