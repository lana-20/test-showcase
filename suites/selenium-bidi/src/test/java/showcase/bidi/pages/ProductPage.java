package showcase.bidi.pages;

import org.openqa.selenium.WebDriver;

public final class ProductPage extends Page {
    public ProductPage(WebDriver driver) {
        super(driver);
    }

    public ProductPage addToCart(int quantity) {
        raiseQuantity(quantity);
        add();
        return this;
    }

    public ProductPage addToCart(String size, int quantity) {
        click("size_" + size);
        return addToCart(quantity);
    }

    /** From 1, which a product opens with. */
    public void raiseQuantity(int to) {
        for (int i = 1; i < to; i++) {
            click("qtyPlus");
        }
        expectText("qtyValue", String.valueOf(to));
    }

    public void expectNoMore() {
        expectDisabled("qtyPlus");
    }

    public void add() {
        click("addToCart");
        visible(testId("addedNotice"));
    }

    public CatalogPage backToCatalog() {
        click("backBtn");
        return new CatalogPage(driver).waitUntilShown();
    }
}
