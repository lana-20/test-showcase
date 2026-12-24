namespace Showcase.Mobium;

/// <summary>One product: its size, where it has one, its quantity, and Add to cart.</summary>
public sealed class ProductScreen(DeviceSession session)
{
    const string TitleText = "testid=productTitle";

    public ProductScreen ExpectTitle(string title)
    {
        session.ExpectText(TitleText, title);
        return this;
    }

    public void ChooseSize(string size) => session.Tap($"testid=size_{size}");

    public ProductScreen AddToCart(string? size = null, int quantity = 1)
    {
        if (size != null) ChooseSize(size);
        RaiseQuantity(quantity);
        Add();
        return this;
    }

    /// <summary>From 1, which a product opens with.</summary>
    public void RaiseQuantity(int to)
    {
        for (var i = 1; i < to; i++) session.Tap("testid=qtyPlus");
        session.ExpectText("testid=qtyValue", to.ToString());
    }

    public void ExpectNoMore() => session.ExpectDisabled("testid=qtyPlus");

    public void Add()
    {
        session.Tap("testid=addToCart");
        session.WaitFor("testid=addedNotice");
    }

    public CatalogScreen BackToCatalog()
    {
        session.Tap("testid=backBtn");
        return new CatalogScreen(session).WaitShown();
    }

    /// <summary>The tab, not the notice's View cart: the notice leaves after a moment.</summary>
    public CartScreen ViewCart() => CartScreen.Open(session);
}
