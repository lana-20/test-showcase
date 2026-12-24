using System.Text.Json;

namespace Showcase.Mobium;

/// <summary>
/// The tests around the purchase, the suite's second shard: their names, inputs and
/// expected texts, from suites/common/store-cases.json, which the build copies
/// beside the tests.
/// </summary>
public sealed record StoreCases(string Tag, StoreInput Input, StoreExpected Expected, Dictionary<string, StoreCase> Tests)
{
    public static StoreCases Load() => JsonSerializer.Deserialize<StoreCases>(
        File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "store-cases.json")),
        new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
}

public sealed record StoreInput(StoreItem Item, string UnknownCode, string OnceCode, Card DeclinedCard, int MaxQuantity);

public sealed record StoreItem(string Product, string Title);

public sealed record StoreExpected(string UnknownCode, string ItemTotal, string Declined, string EmptyCart, string UsedCode);

public sealed record StoreCase(string Test);
