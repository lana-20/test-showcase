namespace Showcase.Mobium;

/// <summary>The order before it is placed: every amount, and Place order.</summary>
public sealed class ReviewScreen(DeviceSession session)
{
    public void ExpectSummary(Summary amounts)
    {
        ExpectAmount("sumMerch", amounts.Merchandise);
        ExpectAmount("sumDiscount", amounts.Discount);
        ExpectAmount("sumShipping", amounts.Shipping);
        ExpectAmount("sumTax", amounts.Tax);
        ExpectAmount("sumTotal", amounts.Total);
    }

    public OrderScreens PlaceOrder()
    {
        session.Tap("testid=placeOrder");
        return new OrderScreens(session);
    }

    void ExpectAmount(string testId, string amount)
    {
        session.ScrollTo($"testid={testId}");
        session.ExpectText($"testid={testId}", amount);
    }
}
