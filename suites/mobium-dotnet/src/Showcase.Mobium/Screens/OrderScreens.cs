namespace Showcase.Mobium;

/// <summary>The confirmation, and the Orders tab.</summary>
public sealed class OrderScreens(DeviceSession session)
{
    /// <summary>Placing takes a moment: wait, never sleep.</summary>
    public void ExpectPlaced(string number, string total)
    {
        ExpectNumber(number);
        session.ExpectText("testid=confirmTotal", total);
    }

    public void ExpectNumber(string number) =>
        session.ExpectText("testid=orderNumber", $"Order {number} placed", seconds: 20);

    public CatalogScreen KeepShopping()
    {
        session.Tap("testid=keepShopping");
        return new CatalogScreen(session).WaitShown();
    }

    public void OpenOrders() => session.Tap("testid=tab_orders");

    public void ExpectOnlyOrder(string number)
    {
        session.ExpectText("testid=orderCount", "1 order");
        session.WaitFor($"testid=order_{number}");
    }
}
