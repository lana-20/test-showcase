package showcase.bidi.pages;

import org.openqa.selenium.WebDriver;

public final class ProductPage extends Page {
    public ProductPage(WebDriver driver) {
        super(driver);
    }

    public ProductPage addToCart(int quantity) {
        for (int i = 1; i < quantity; i++) {
            click("qtyPlus");
        }
        expectText("qtyValue", String.valueOf(quantity));
        click("addToCart");
        visible(testId("addedNotice"));
        return this;
    }

    public ProductPage addToCart(String size, int quantity) {
        click("size_" + size);
        return addToCart(quantity);
    }

    public CatalogPage backToCatalog() {
        click("backBtn");
        return new CatalogPage(driver).waitUntilShown();
    }

    public CartPage viewCart() {
        click("tab_cart");
        visible(testId("cartList"));
        return new CartPage(driver);
    }
}
