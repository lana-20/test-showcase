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
            raiseQuantity(quantity);
            add();
        });
        return this;
    }

    public ProductScreen addToCart(String size, int quantity) {
        tap("size_" + size);
        return addToCart(quantity);
    }

    /** From 1, which a product opens with. */
    public void raiseQuantity(int to) {
        for (int i = 1; i < to; i++) {
            tap("qtyPlus");
        }
        expectText("qtyValue", String.valueOf(to));
    }

    public void expectNoMore() {
        expectDisabled("qtyPlus");
    }

    public void add() {
        tap("addToCart");
        visible(rid("addedNotice"));
    }

    public CatalogScreen backToCatalog() {
        tap("backBtn");
        return new CatalogScreen(driver).waitShown();
    }
}
