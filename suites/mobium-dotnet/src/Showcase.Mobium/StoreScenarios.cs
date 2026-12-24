using Allure.Net.Commons;

namespace Showcase.Mobium;

/// <summary>
/// What a shopper meets around the purchase, as plain methods like the purchase in
/// <see cref="Scenarios"/>. Every check is a wait for exactly the expected text or state.
/// </summary>
public static class StoreScenarios
{
    static readonly StoreCases Cases = StoreCases.Load();
    static readonly Purchase Purchase = Purchase.Load();
    static StoreInput Input => Cases.Input;
    static StoreExpected Expected => Cases.Expected;

    public static void UnknownCode(DeviceSession s)
    {
        Begin("unknownCode");
        var cart = Steps.Run("Given a mug is in the cart", () => AddMug(s, s.LaunchFresh()));
        Steps.Run("When the code WELCOME99 is applied", () => cart.ApplyCode(Input.UnknownCode));
        Steps.Run("Then the store says the code isn't valid", () => cart.ExpectCodeMessage(Expected.UnknownCode));
        Steps.Run("And the total stays the same", () => cart.ExpectTotal(Expected.ItemTotal));
    }

    public static void DeclinedCard(DeviceSession s)
    {
        Begin("declinedCard");
        var cart = Steps.Run("Given a mug is in the cart", () => AddMug(s, s.LaunchFresh()));
        var review = Steps.Run("And checkout is filled in with a card that is declined", () => CheckOut(cart, Input.DeclinedCard));
        Steps.Run("When the order is placed", () => { review.PlaceOrder(); });
        Steps.Run("Then the store says the card was declined", () => review.ExpectPaymentError(Expected.Declined));
        Steps.Run("And the mug is still in the cart", () => CartScreen.Open(s).ExpectQuantity(Input.Item.Product, 1));
    }

    public static void QuantityLimit(DeviceSession s)
    {
        Begin("quantityLimit");
        var product = Steps.Run("Given the mug is open", () => OpenMug(s.LaunchFresh()));
        Steps.Run("When its quantity is raised to 10", () => product.RaiseQuantity(Input.MaxQuantity));
        Steps.Run("Then it can't be raised further", product.ExpectNoMore);
        Steps.Run("When 10 are added to the cart", product.Add);
        var cart = Steps.Run("Then the cart shows 10 items", () =>
        {
            var opened = product.ViewCart();
            CartScreen.ExpectCount(s, Input.MaxQuantity);
            return opened;
        });
        Steps.Run("And the cart can't raise it further", () => cart.ExpectNoMore(Input.Item.Product));
    }

    public static void LastItemRemoved(DeviceSession s)
    {
        Begin("lastItemRemoved");
        var cart = Steps.Run("Given a mug is in the cart", () => AddMug(s, s.LaunchFresh()));
        Steps.Run("When the mug is removed", () => cart.RemoveLast(Input.Item.Product));
        Steps.Run("Then the cart says it is empty", () =>
        {
            cart.ExpectEmpty(Expected.EmptyCart);
            CartScreen.ExpectCount(s, 0);
        });
    }

    public static void CodeUsedOnce(DeviceSession s)
    {
        Begin("codeUsedOnce");
        var orders = Steps.Run("Given an order was placed with the code WELCOME10", () =>
        {
            var first = AddMug(s, s.LaunchFresh());
            first.ApplyCode(Input.OnceCode, Purchase.Expected.CodeMessage);
            var placed = CheckOut(first, Purchase.Input.Card).PlaceOrder();
            placed.ExpectNumber(Purchase.Expected.OrderNumber);
            return placed;
        });
        var cart = Steps.Run("And another mug is in the cart", () => AddMug(s, orders.KeepShopping()));
        Steps.Run("When the code WELCOME10 is applied", () => cart.ApplyCode(Input.OnceCode));
        Steps.Run("Then the store says the code was already used", () => cart.ExpectCodeMessage(Expected.UsedCode));
    }

    static void Begin(string key)
    {
        AllureApi.SetTestName(Cases.Tests[key].Test);
        AllureApi.AddTags(Cases.Tag);
    }

    static ProductScreen OpenMug(CatalogScreen catalog) =>
        catalog.OpenProduct(Input.Item.Product).ExpectTitle(Input.Item.Title);

    /// <summary>Adds one mug, from the catalog, and opens the cart.</summary>
    static CartScreen AddMug(DeviceSession s, CatalogScreen catalog)
    {
        var cart = OpenMug(catalog).AddToCart().ViewCart();
        CartScreen.ExpectCount(s, 1);
        return cart;
    }

    static ReviewScreen CheckOut(CartScreen cart, Card card)
    {
        var checkout = cart.Checkout().ChooseDelivery(Purchase.Input.Delivery);
        checkout.EnterAddress(Purchase.Input.Address);
        return checkout.PayWith(card);
    }
}
