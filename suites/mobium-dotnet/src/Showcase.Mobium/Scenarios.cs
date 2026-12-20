using System.Collections;
using Allure.Net.Commons;
using Mobium;

namespace Showcase.Mobium;

/// <summary>
/// The test scenarios, as plain methods. Each one drives Morpho Market and returns
/// what it saw, usually the line the store shows; the test
/// projects decide how to assert on it, in their own runner's style. Waiting
/// is Mobium's: every action re-resolves its target and every check is a
/// WaitFor, so nothing here sleeps.
/// </summary>
public static class Scenarios
{
    /// <summary>
    /// The purchase, end to end. Every suite runs it: its steps, inputs
    /// and expected texts come from purchase.json, and every check is a wait
    /// for exactly that text, so a wrong one throws here, under each runner.
    /// </summary>
    public static void BuyTwoTeesAndAMug(DeviceSession s)
    {
        var purchase = Purchase.Load();
        AllureApi.SetTestName(purchase.Test);
        AllureApi.AddTags(purchase.Tag);
        var (order, expected) = (purchase.Input, purchase.Expected);
        var (tee, mug) = (order.Items[0], order.Items[1]);

        var catalog = Steps.Run("Given the store is open with an empty cart", s.LaunchFresh);
        var product = Steps.Run("When the Logo Tee is opened", () => catalog.OpenProduct(tee.Product).ExpectTitle(tee.Title));
        Steps.Run("And 2 in size M are added to the cart", () => { product.AddToCart(tee.Size, tee.Quantity); });
        Steps.Run("And the catalog is opened again", () => { product.BackToCatalog(); });
        product = Steps.Run("And the Wait For It Mug is opened", () => catalog.OpenProduct(mug.Product).ExpectTitle(mug.Title));
        Steps.Run("And 1 is added to the cart", () => { product.AddToCart(quantity: mug.Quantity); });
        var cart = Steps.Run("Then the cart shows 3 items", () =>
        {
            var opened = product.ViewCart();
            CartScreen.ExpectCount(s, expected.CartCount);
            return opened;
        });
        Steps.Run("When the code WELCOME10 is applied", () => cart.ApplyCode(order.Code, expected.CodeMessage));
        var checkout = Steps.Run("And standard delivery is chosen at checkout", () => cart.Checkout().ChooseDelivery(order.Delivery));
        Steps.Run("And the delivery address is entered", () => checkout.EnterAddress(order.Address));
        var review = Steps.Run("And the approved test card is entered", () => checkout.PayWith(order.Card));
        Steps.Run("Then every line of the order summary is right", () => review.ExpectSummary(expected.Summary));
        var orders = Steps.Run("When the order is placed", review.PlaceOrder);
        Steps.Run("Then the order is confirmed and the cart is empty", () =>
        {
            orders.ExpectPlaced(expected.OrderNumber, expected.Total);
            CartScreen.ExpectCount(s, 0);
        });
        Steps.Run("And the order is listed in Orders", () =>
        {
            orders.OpenOrders();
            orders.ExpectOnlyOrder(expected.OrderNumber);
        });
    }
}
