using NUnit.Framework;

namespace Showcase.Mobium.NUnit;

[Category("home")]
public sealed class HomeTests : MobiumTest
{
    [Test, Category("smoke")]
    public void Session_is_on_an_Android_emulator()
    {
        var facts = Scenarios.SessionIsOnAnEmulator(Device);

        Assert.Multiple(() =>
        {
            Assert.That(facts.Platform, Is.EqualTo("android"));
            Assert.That(facts.EmulatorListed, Is.True, "no Android emulator in mobium devices");
            Assert.That(facts.AppInstalled, Is.True, "MobiumApp is not installed");
        });
    }

    [TestCase("Login Demo")]
    [TestCase("Form Demo")]
    [TestCase("Dialog Demo")]
    [Category("smoke")]
    public void Map_lists_a_demo_with_refs(string demo)
    {
        var elements = Scenarios.MapHome(Device);

        Assert.That(elements.Select(e => e.Label), Has.Member(demo));
        Assert.That(elements.Select(e => e.Ref), Is.All.Match("^@e[0-9]+$"));
    }

    static IEnumerable<TestCaseData> Demos() =>
        ScenarioData.Demos.Select(d => new TestCaseData(d.Key, d.Ready).SetArgDisplayNames(d.Key, d.Ready));

    [TestCaseSource(nameof(Demos))]
    public void Demo_opens_its_screen(string key, string ready)
    {
        var element = Scenarios.OpenDemo(Device, key, ready);

        Assert.That(element.Ref, Does.StartWith("@e"));
    }
}
