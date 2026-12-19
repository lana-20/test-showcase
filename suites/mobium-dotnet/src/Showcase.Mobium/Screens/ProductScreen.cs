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

    /// <summary>The title the page shows once it is open.</summary>
    public string Title()
    {
        session.WaitFor(TitleText);
        return session.Text(TitleText);
    }

    public void ChooseSize(string size) => session.Tap($"testid=size_{size}");

    /// <summary>Maps the page, so that map_diff has something to compare with.</summary>
    public void Map() => session.Map(TitleText);

    public ProductScreen AddToCart(string? size = null, int quantity = 1)
    {
        if (size != null) ChooseSize(size);
        for (var i = 1; i < quantity; i++) session.Tap("testid=qtyPlus");
        session.ExpectText("testid=qtyValue", quantity.ToString());
        session.Tap("testid=addToCart");
        session.WaitFor("testid=addedNotice");
        return this;
    }

    public CatalogScreen BackToCatalog()
    {
        session.Tap("testid=backBtn");
        return new CatalogScreen(session).WaitShown();
    }

    /// <summary>The tab, not the notice's View cart: the notice leaves after a moment.</summary>
    public CartScreen ViewCart()
    {
        session.Tap("testid=tab_cart");
        session.WaitFor("testid=cartList");
        return new CartScreen(session);
    }
}
