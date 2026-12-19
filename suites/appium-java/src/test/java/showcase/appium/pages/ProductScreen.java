package showcase.appium.pages;

import io.appium.java_client.android.AndroidDriver;
import io.qameta.allure.Allure;

/** One product: its size, where it has one, its quantity, and Add to cart. */
public final class ProductScreen extends Screen {
    public ProductScreen(AndroidDriver driver) {
        super(driver);
    }

    public ProductScreen expectTitle(String title) {
        expectText("productTitle", title);
        return this;
    }

    public ProductScreen addToCart(int quantity) {
        Allure.step("Add " + quantity + " to the cart", () -> {
            for (int i = 1; i < quantity; i++) {
                tap("qtyPlus");
            }
            expectText("qtyValue", String.valueOf(quantity));
            tap("addToCart");
            visible(rid("addedNotice"));
        });
        return this;
    }

    public ProductScreen addToCart(String size, int quantity) {
        tap("size_" + size);
        return addToCart(quantity);
    }

    public CatalogScreen backToCatalog() {
        tap("backBtn");
        return new CatalogScreen(driver).waitShown();
    }

    /** The tab, not the notice's View cart: the notice leaves after a moment. */
    public CartScreen viewCart() {
        tap("tab_cart");
        visible(rid("cartList"));
        return new CartScreen(driver);
    }
}
