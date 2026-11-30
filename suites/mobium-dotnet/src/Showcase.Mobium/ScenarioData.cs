namespace Showcase.Mobium;

/// <summary>
/// Data for the data-driven tests, in one place. The NUnit [TestCaseSource],
/// xUnit [MemberData] and MSTest [DynamicData] tests all read these, and the
/// inline cases ([TestCase], [InlineData], [DataRow]) repeat the same values.
/// </summary>
public static class ScenarioData
{
    /// <summary>
    /// A demo's key on the home screen, and a control its screen shows once it
    /// is open. A control, not a line of text: only what can be acted on has a ref.
    /// </summary>
    public static readonly (string Key, string Ready)[] Demos =
    [
        ("login", "username"),
        ("form", "termsCheck"),
        ("dialogs", "twoButtonBtn"),
        ("feed", "feedRow1"),
    ];

    public static IEnumerable<object[]> DemoScreens => Demos.Select(d => new object[] { d.Key, d.Ready });
}
