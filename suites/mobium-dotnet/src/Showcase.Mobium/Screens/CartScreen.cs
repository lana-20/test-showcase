using Mobium;

namespace Showcase.Mobium;

/// <summary>The cart: its lines, the discount code and the totals.</summary>
public sealed class CartScreen(DeviceSession session)
{
    const string CodeMessage = "testid=codeMessage";

    /// <summary>The Cart tab says its count in its label, as a screen reader reads it.</summary>
    public static void ExpectCount(DeviceSession session, int count) =>
        session.WaitFor($"label=\"Cart, {count} item{(count == 1 ? "" : "s")}\"");

    public void ApplyCode(string code)
    {
        session.Fill("testid=codeField", code);
        session.Tap("testid=applyCode");
    }

    /// <summary>Waits until the store says exactly this about the code.</summary>
    public void ExpectCodeMessage(string message) => session.ExpectText(CodeMessage, message);

    public void ExpectNoDiscount() => session.WaitFor("testid=sumDiscount", Until.Hidden(), "hidden");

    /// <summary>Applies a code and waits until the store says exactly <paramref name="expected"/>.</summary>
    public void ApplyCode(string code, string expected)
    {
        ApplyCode(code);
        ExpectCodeMessage(expected);
    }

    /// <summary>Presses the line's minus; at one left, the store asks first. Returns what it asks.</summary>
    public string TakeOneOff(string product)
    {
        session.Tap($"testid=lineMinus_{product}");
        session.WaitFor("testid=removeConfirm");
        return session.Alert();
    }

    public void Answer(string button) => session.PressAlertButton(button);

    public void ExpectQuantity(string product, int quantity) =>
        session.ExpectText($"testid=lineQty_{product}", quantity.ToString());

    public void ExpectEmpty()
    {
        session.WaitFor("testid=emptyCart");
        session.WaitFor("testid=checkoutBtn", Until.Disabled(), "disabled");
    }

    public CheckoutScreens Checkout()
    {
        session.Tap("testid=checkoutBtn");
        return new CheckoutScreens(session);
    }
}
