using Xunit;

namespace Showcase.Mobium.Xunit;

[Trait("Category", "catalog")]
public sealed class CatalogTests(DeviceFixture fixture) : MobiumTest(fixture)
{
    [Fact, Trait("Category", "smoke")]
    public void Session_is_on_an_Android_emulator() => Run(() =>
    {
        var facts = Scenarios.SessionIsOnAnEmulator(Device);

        Assert.Equal("android", facts.Platform);
        Assert.True(facts.EmulatorListed, "no Android emulator in mobium devices");
        Assert.True(facts.AppInstalled, "Morpho Market is not installed");
    });

    [Theory, Trait("Category", "smoke")]
    [InlineData("tee")]
    [InlineData("hoodie")]
    [InlineData("hat")]
    public void Map_lists_a_product_with_refs(string product) => Run(() =>
    {
        var elements = Scenarios.MapCatalog(Device);

        Assert.Contains(elements, e => e.Locator == $"testid=product_{product}");
        Assert.All(elements, e => Assert.Matches("^@e[0-9]+$", e.Ref));
    });

    public static IEnumerable<object[]> Products => ScenarioData.ProductPages;

    [Theory]
    [MemberData(nameof(Products))]
    public void Product_opens_its_page(string product, string title) => Run(() =>
    {
        Assert.Equal(title, Scenarios.OpenProduct(Device, product));
    });
}
