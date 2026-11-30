using Xunit;

namespace Showcase.Mobium.Xunit;

[Trait("Category", "home")]
public sealed class HomeTests(DeviceFixture fixture) : MobiumTest(fixture)
{
    [Fact, Trait("Category", "smoke")]
    public void Session_is_on_an_Android_emulator() => Run(() =>
    {
        var facts = Scenarios.SessionIsOnAnEmulator(Device);

        Assert.Equal("android", facts.Platform);
        Assert.True(facts.EmulatorListed, "no Android emulator in mobium devices");
        Assert.True(facts.AppInstalled, "MobiumApp is not installed");
    });

    [Theory, Trait("Category", "smoke")]
    [InlineData("Login Demo")]
    [InlineData("Form Demo")]
    [InlineData("Dialog Demo")]
    public void Map_lists_a_demo_with_refs(string demo) => Run(() =>
    {
        var elements = Scenarios.MapHome(Device);

        Assert.Contains(elements, e => e.Label == demo);
        Assert.All(elements, e => Assert.Matches("^@e[0-9]+$", e.Ref));
    });

    public static IEnumerable<object[]> Demos => ScenarioData.DemoScreens;

    [Theory]
    [MemberData(nameof(Demos))]
    public void Demo_opens_its_screen(string key, string ready) => Run(() =>
    {
        var element = Scenarios.OpenDemo(Device, key, ready);

        Assert.StartsWith("@e", element.Ref);
    });
}
