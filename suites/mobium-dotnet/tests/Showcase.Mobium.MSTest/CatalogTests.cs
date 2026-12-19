using Microsoft.VisualStudio.TestTools.UnitTesting;

namespace Showcase.Mobium.MSTest;

[TestClass]
[TestCategory("catalog")]
public sealed class CatalogTests : MobiumTest
{
    /// <summary>[ClassInitialize] runs once before this class's first test; here it checks the app to install is there.</summary>
    [ClassInitialize]
    public static void ApkIsThere(TestContext context) =>
        Assert.IsTrue(File.Exists(Environment.GetEnvironmentVariable("APP_PATH") ?? "apps/MorphoMarket-android.apk"),
            "Morpho Market APK not found; set APP_PATH");

    [TestMethod, TestCategory("smoke")]
    public void Session_is_on_an_Android_emulator() => Run(() =>
    {
        var facts = Scenarios.SessionIsOnAnEmulator(Device);

        Assert.AreEqual("android", facts.Platform);
        Assert.IsTrue(facts.EmulatorListed, "no Android emulator in mobium devices");
        Assert.IsTrue(facts.AppInstalled, "Morpho Market is not installed");
    });

    [TestMethod, TestCategory("smoke")]
    [DataRow("tee")]
    [DataRow("hoodie")]
    [DataRow("hat")]
    public void Map_lists_a_product_with_refs(string product) => Run(() =>
    {
        var elements = Scenarios.MapCatalog(Device);

        Assert.IsTrue(elements.Any(e => e.Locator == $"testid=product_{product}"),
            $"{product} not in {string.Join(", ", elements.Select(e => e.Locator))}");
        foreach (var e in elements) StringAssert.Matches(e.Ref, new System.Text.RegularExpressions.Regex("^@e[0-9]+$"));
    }, product);

    public static IEnumerable<object[]> Products => ScenarioData.ProductPages;

    [TestMethod]
    [DynamicData(nameof(Products))]
    public void Product_opens_its_page(string product, string title) => Run(() =>
    {
        Assert.AreEqual(title, Scenarios.OpenProduct(Device, product));
    }, product, title);
}
