using Mobium;

namespace Showcase.Mobium;

/// <summary>Morpho Market's catalog: a list of products, each opened by its id ("tee" opens product_tee).</summary>
public sealed class CatalogScreen(DeviceSession session)
{
    public CatalogScreen WaitShown()
    {
        session.WaitFor(DeviceSession.CatalogReady);
        return this;
    }

    public IList<Element> Map() => session.Map(DeviceSession.CatalogReady);

    /// <summary>Opens a product by its id; Mobium scrolls the catalog to it.</summary>
    public ProductScreen OpenProduct(string product)
    {
        session.Tap($"testid=product_{product}");
        return new ProductScreen(session);
    }

    /// <summary>Taps a button the store does not have, to see how Mobium refuses it.</summary>
    public void TapMissingButton() => session.Tap("testid=noSuchButton");
}
