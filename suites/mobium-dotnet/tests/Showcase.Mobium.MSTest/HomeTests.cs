using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace Showcase.Mobium.MSTest;

[TestClass]
[TestCategory("home")]
public sealed class HomeTests : MobiumTest
{
    /// <summary>[ClassInitialize] runs once before this class's first test; here it checks the app to install is there.</summary>
    [ClassInitialize]
    public static void ApkIsThere(TestContext context) =>
        Assert.IsTrue(File.Exists(Environment.GetEnvironmentVariable("APP_PATH") ?? "apps/MobiumApp-android.apk"),
            "MobiumApp APK not found; set APP_PATH");

    [TestMethod, TestCategory("smoke")]
    public void Session_is_on_an_Android_emulator() => Run(() =>
    {
        var facts = Scenarios.SessionIsOnAnEmulator(Device);

        Assert.AreEqual("android", facts.Platform);
        Assert.IsTrue(facts.EmulatorListed, "no Android emulator in mobium devices");
        Assert.IsTrue(facts.AppInstalled, "MobiumApp is not installed");
    });

    [TestMethod, TestCategory("smoke")]
    [DataRow("Login Demo")]
    [DataRow("Form Demo")]
    [DataRow("Dialog Demo")]
    public void Map_lists_a_demo_with_refs(string demo) => Run(() =>
    {
        var elements = Scenarios.MapHome(Device);

        Assert.IsTrue(elements.Any(e => e.Label == demo),
            $"{demo} not in {string.Join(", ", elements.Select(e => e.Label))}");
        foreach (var e in elements) StringAssert.Matches(e.Ref, new System.Text.RegularExpressions.Regex("^@e[0-9]+$"));
    }, demo);

    public static IEnumerable<object[]> Demos => ScenarioData.DemoScreens;

    [TestMethod]
    [DynamicData(nameof(Demos))]
    public void Demo_opens_its_screen(string key, string ready) => Run(() =>
    {
        var element = Scenarios.OpenDemo(Device, key, ready);

        StringAssert.StartsWith(element.Ref, "@e");
    }, key, ready);
}
