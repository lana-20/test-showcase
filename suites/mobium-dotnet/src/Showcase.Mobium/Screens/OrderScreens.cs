namespace Showcase.Mobium;

/// <summary>The confirmation, and the Orders tab.</summary>
public sealed class OrderScreens(DeviceSession session)
{
    /// <summary>Placing takes a moment: wait, never sleep.</summary>
    public void ExpectPlaced(string number, string total)
    {
        session.ExpectText("testid=orderNumber", $"Order {number} placed", seconds: 20);
        session.ExpectText("testid=confirmTotal", total);
    }

    public void OpenOrders() => session.Tap("testid=tab_orders");

    public void ExpectOnlyOrder(string number)
    {
        session.ExpectText("testid=orderCount", "1 order");
        session.WaitFor($"testid=order_{number}");
    }
}
