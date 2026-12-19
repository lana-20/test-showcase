using NUnit.Framework;

namespace Showcase.Mobium.NUnit;

[Category("catalog")]
public sealed class CatalogTests : MobiumTest
{
    [Test, Category("smoke")]
    public void Session_is_on_an_Android_emulator()
    {
        var facts = Scenarios.SessionIsOnAnEmulator(Device);

        Assert.Multiple(() =>
        {
            Assert.That(facts.Platform, Is.EqualTo("android"));
            Assert.That(facts.EmulatorListed, Is.True, "no Android emulator in mobium devices");
            Assert.That(facts.AppInstalled, Is.True, "Morpho Market is not installed");
        });
    }

    [TestCase("tee")]
    [TestCase("hoodie")]
    [TestCase("hat")]
    [Category("smoke")]
    public void Map_lists_a_product_with_refs(string product)
    {
        var elements = Scenarios.MapCatalog(Device);

        Assert.That(elements.Select(e => e.Locator), Has.Member($"testid=product_{product}"));
        Assert.That(elements.Select(e => e.Ref), Is.All.Match("^@e[0-9]+$"));
    }

    static IEnumerable<TestCaseData> Products() =>
        ScenarioData.Products.Select(p => new TestCaseData(p.Product, p.Title).SetArgDisplayNames(p.Product, p.Title));

    [TestCaseSource(nameof(Products))]
    public void Product_opens_its_page(string product, string title)
    {
        Assert.That(Scenarios.OpenProduct(Device, product), Is.EqualTo(title));
    }
}
