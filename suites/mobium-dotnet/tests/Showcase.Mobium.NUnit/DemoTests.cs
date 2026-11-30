using Mobium;
using NUnit.Framework;

namespace Showcase.Mobium.NUnit;

[Category("demos")]
public sealed class DemoTests : MobiumTest
{
    [TestCase("wrongpass", "Incorrect username or password.")]
    [TestCase(LoginScreen.Password, "Welcome, mobium!")]
    public void Sign_in_reports_its_outcome(string password, string expected)
    {
        Assert.That(Scenarios.SignIn(Device, password), Is.EqualTo(expected));
    }

    [Test]
    public void Form_controls_report_their_state()
    {
        var states = Scenarios.SetAndUnsetControls(Device);

        Assert.That(states, Is.EqualTo(new Scenarios.FormStates(Scenarios.FormSet, Scenarios.FormUnset)));
    }

    [Test]
    public void Map_diff_reports_what_a_tap_changed()
    {
        var changed = Scenarios.MapDiffAfterTicking(Device);

        Assert.That(changed, Has.Some.Matches<Scenarios.Change>(c => c.IsTheTermsCheckbox), "the checkbox is not in map_diff");
    }

    [Test, Category("dialogs")]
    public void Two_button_dialog_is_read_and_answered()
    {
        var outcome = Scenarios.AnswerTwoButtonDialog(Device);

        Assert.That(outcome.TextWhileOpen, Does.StartWith("Discard changes?"));
        Assert.That(outcome.Outcome, Is.EqualTo("two-button: Discard"));
    }

    [Test]
    public void Tap_scrolls_to_a_row_on_the_next_page()
    {
        Assert.That(Scenarios.TapRowOnTheNextPage(Device), Does.Contain("tapped: Row 25"));
    }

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
