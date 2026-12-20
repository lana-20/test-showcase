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
    public sealed record SessionFacts(string Platform, bool EmulatorListed, bool AppInstalled);

    /// <summary>One entry of map_diff's "changed" list: the element after the change, and what changed.</summary>
    public sealed record Change(string Locator, string Label, string What);

    /// <summary>The session is on an Android emulator, and Morpho Market is installed on it.</summary>
    public static SessionFacts SessionIsOnAnEmulator(DeviceSession s) => new(
        s.Device.Session?.Platform ?? "",
        s.Devices().Any(d => d.Platform == "android" && d.Emulator),
        Adb.Run("shell", "pm", "list", "packages", DeviceSession.Package).Contains(DeviceSession.Package));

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

    /// <summary>Maps the catalog of a freshly launched store.</summary>
    public static IList<Element> MapCatalog(DeviceSession s) => s.LaunchFresh().Map();

    /// <summary>Opens a product (Mobium scrolls to one below the fold) and returns the title its page shows.</summary>
    public static string OpenProduct(DeviceSession s, string product) => s.LaunchFresh().OpenProduct(product).Title();

    // The shorter tests every Android suite runs: their steps, inputs and
    // expected texts come from store.json, and every check is a wait, so a
    // wrong text throws here, under each runner.

    public static void ScrollToAProductBelowTheFold(DeviceSession s)
    {
        var fold = StoreScenario.Begin("belowTheFold");
        var catalog = Steps.Run("Given the store is open with an empty cart", s.LaunchFresh);
        var product = Steps.Run("When the CHALLENGES Sticker Pack is opened from below the fold", () =>
            catalog.OpenProduct(fold.Input!["product"]));
        Steps.Run("Then its page shows its name", () => { product.ExpectTitle(fold.Expected["title"]); });
    }

    public static void ApplyARefusedCode(DeviceSession s)
    {
        var refused = StoreScenario.Begin("refusedCode");
        var cart = CartWithAMug(s);
        Steps.Run("When the code EXPIRED20 is applied", () => cart.ApplyCode(refused.Input!["code"]));
        Steps.Run("Then the store says the code has expired", () => cart.ExpectCodeMessage(refused.Expected["codeMessage"]));
        Steps.Run("And nothing is taken off", cart.ExpectNoDiscount);
    }

    public static void RemoveTheLastItem(DeviceSession s)
    {
        var removal = StoreScenario.Begin("removeLastItem");
        var cart = CartWithAMug(s);
        var question = Steps.Run("When the mug is taken off", () => cart.TakeOneOff(Mug));
        Steps.Run("Then the store asks before removing it", () =>
        {
            if (!question.StartsWith(removal.Expected["question"], StringComparison.Ordinal))
                throw new InvalidOperationException($"the store asked {question}, not {removal.Expected["question"]}");
        });
        Steps.Run("When the question is canceled", () => cart.Answer("Cancel"));
        Steps.Run("Then the cart still has one mug", () => cart.ExpectQuantity(Mug, 1));
        Steps.Run("When the mug is taken off again and that is confirmed", () =>
        {
            cart.TakeOneOff(Mug);
            cart.Answer("Remove");
        });
        Steps.Run("Then the cart is empty", cart.ExpectEmpty);
    }

    public static void SubmitAnIncompleteAddress(DeviceSession s)
    {
        var errors = StoreScenario.Begin("addressErrors");
        var cart = CartWithAMug(s);
        var checkout = Steps.Run("And standard delivery is chosen at checkout", () =>
            cart.Checkout().ChooseDelivery(Purchase.Load().Input.Delivery));
        Steps.Run("When the address is submitted with only the ZIP 123", () =>
            checkout.SubmitAddressWithOnlyZip(errors.Input!["zip"]));
        Steps.Run("Then the form says what is wrong with the name, the state and the ZIP", () =>
        {
            foreach (var field in new[] { "name", "state", "zip" }) checkout.ExpectFieldError(field, errors.Expected[field]);
        });
    }

    static string Mug => Purchase.Load().Input.Items[1].Product;

    static CartScreen CartWithAMug(DeviceSession s) => Steps.Run("Given the cart is open with one mug in it", () =>
        s.LaunchFresh().OpenProduct(Mug).AddToCart().ViewCart());

    /// <summary>Maps the tee's page, chooses size M, then returns what map_diff says changed.</summary>
    public static IList<Change> MapDiffAfterChoosingSizeM(DeviceSession s)
    {
        var tee = s.LaunchFresh().OpenProduct("tee").ExpectTitle("Logo Tee");
        tee.Map();
        tee.ChooseSize("M");
        var diff = s.MapDiff();
        var changed = new List<Change>();
        if (diff.TryGetValue("changed", out var raw) && raw is IEnumerable entries)
        {
            foreach (var entry in entries.OfType<IDictionary<string, object?>>())
            {
                var after = entry.TryGetValue("after", out var a) ? a as IDictionary<string, object?> : null;
                var locator = after != null && after.TryGetValue("locator", out var l) && l is IDictionary<string, object?> loc
                    ? $"{Get(loc, "kind")}={Get(loc, "value")}"
                    : "";
                var label = after == null ? "" : Get(after, "label");
                var what = entry.TryGetValue("what", out var w) && w is IEnumerable list && w is not string
                    ? string.Join(",", list.Cast<object?>())
                    : w?.ToString() ?? "";
                changed.Add(new Change(locator, label, what));
            }
        }
        return changed;
    }

    /// <summary>Taps something that is not there. Mobium refuses with NoSuchElementException.</summary>
    public static void TapMissingElement(DeviceSession s)
    {
        s.LaunchFresh().TapMissingButton();
    }

    public static byte[] Screenshot(DeviceSession s)
    {
        s.LaunchFresh();
        var png = s.Screenshot();
        Steps.Attach("catalog", "image/png", png, ".png");
        return png;
    }

    static string Get(IDictionary<string, object?> map, string key) =>
        map.TryGetValue(key, out var value) ? value?.ToString() ?? "" : "";

    public static readonly byte[] PngSignature = [0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A];
}
