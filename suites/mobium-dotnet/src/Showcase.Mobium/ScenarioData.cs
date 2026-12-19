namespace Showcase.Mobium;

/// <summary>
/// Data for the data-driven tests, in one place. The NUnit [TestCaseSource],
/// xUnit [MemberData] and MSTest [DynamicData] tests all read these, and the
/// inline cases ([TestCase], [InlineData], [DataRow]) repeat the same values.
/// </summary>
public static class ScenarioData
{
    /// <summary>A product's id, and the title its page shows. The stickers start below the fold.</summary>
    public static readonly (string Product, string Title)[] Products =
    [
        ("tee", "Logo Tee"),
        ("hoodie", "Map Before You Tap Hoodie"),
        ("mug", "Wait For It Mug"),
        ("stickers", "CHALLENGES Sticker Pack"),
    ];

    public static IEnumerable<object[]> ProductPages => Products.Select(p => new object[] { p.Product, p.Title });
}
