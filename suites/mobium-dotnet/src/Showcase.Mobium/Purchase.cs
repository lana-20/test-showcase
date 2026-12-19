using System.Text.Json;

namespace Showcase.Mobium;

/// <summary>
/// The purchase every suite makes: its steps, inputs and expected
/// texts, from suites/common/purchase.json, which the build copies
/// beside the tests.
/// </summary>
public sealed record Purchase(string Test, string Tag, PurchaseInput Input, PurchaseExpected Expected)
{
    public static Purchase Load() => JsonSerializer.Deserialize<Purchase>(
        File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "purchase.json")),
        new JsonSerializerOptions(JsonSerializerDefaults.Web))!;
}

public sealed record PurchaseInput(Item[] Items, string Code, string Delivery, Address Address, Card Card);

public sealed record PurchaseExpected(int CartCount, string CodeMessage, Summary Summary, string OrderNumber, string Total);

public sealed record Item(string Product, string Title, string? Size, int Quantity);

public sealed record Address(string Name, string Street, string City, string State, string Zip, string Email);

public sealed record Card(string Number, string Expiry, string Cvc, string Name);

public sealed record Summary(string Merchandise, string Discount, string Shipping, string Tax, string Total);
