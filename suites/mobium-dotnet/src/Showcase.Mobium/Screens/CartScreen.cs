using Mobium;

namespace Showcase.Mobium;

/// <summary>The cart: its lines, the discount code and the totals.</summary>
public sealed class CartScreen(DeviceSession session)
{
    const string CodeMessage = "testid=codeMessage";

    /// <summary>The Cart tab says its count in its label, as a screen reader reads it.</summary>
    public static void ExpectCount(DeviceSession session, int count) =>
        session.WaitFor($"label=\"Cart, {count} item{(count == 1 ? "" : "s")}\"");

    public static CartScreen Open(DeviceSession session)
    {
        session.Tap("testid=tab_cart");
        session.WaitFor("testid=cartList");
        return new CartScreen(session);
    }

    public void ExpectTotal(string amount)
    {
        session.ScrollTo("testid=sumTotal");
        session.ExpectText("testid=sumTotal", amount);
    }

    public void ExpectQuantity(string product, int quantity) =>
        session.ExpectText($"testid=lineQty_{product}", quantity.ToString());

    public void ExpectNoMore(string product) => session.ExpectDisabled($"testid=linePlus_{product}");

    /// <summary>Taking one from a line of one asks first.</summary>
    public void RemoveLast(string product)
    {
        session.Tap($"testid=lineMinus_{product}");
        session.Tap("testid=removeConfirm");
    }

    public void ExpectEmpty(string message) => session.ExpectText("testid=emptyCart", message);

    public void ApplyCode(string code)
    {
        session.Fill("testid=codeField", code);
        session.Tap("testid=applyCode");
    }

    /// <summary>Waits until the store says exactly this about the code.</summary>
    public void ExpectCodeMessage(string message) => session.ExpectText(CodeMessage, message);

    /// <summary>Applies a code and waits until the store says exactly <paramref name="expected"/>.</summary>
    public void ApplyCode(string code, string expected)
    {
        ApplyCode(code);
        ExpectCodeMessage(expected);
    }

    public CheckoutScreens Checkout()
    {
        session.Tap("testid=checkoutBtn");
        return new CheckoutScreens(session);
    }
}
