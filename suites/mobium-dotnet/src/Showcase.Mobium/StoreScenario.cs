using System.Text.Json;
using Allure.Net.Commons;

namespace Showcase.Mobium;

/// <summary>
/// One of the shorter tests every Android suite runs: its name, tag, inputs
/// and expected texts, from suites/common/store.json, which the build copies
/// beside the tests.
/// </summary>
public sealed record StoreScenario(string Test, string Tag, Dictionary<string, string>? Input, Dictionary<string, string> Expected)
{
    sealed record SharedFile(Dictionary<string, StoreScenario> Tests);

    /// <summary>Loads the scenario, and names and tags the running test as the shared one.</summary>
    public static StoreScenario Begin(string key)
    {
        var scenario = JsonSerializer.Deserialize<SharedFile>(
            File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "store.json")),
            new JsonSerializerOptions(JsonSerializerDefaults.Web))!.Tests[key];
        AllureApi.SetTestName(scenario.Test);
        AllureApi.AddTags(scenario.Tag);
        return scenario;
    }
}
