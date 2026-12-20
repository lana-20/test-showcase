package showcase.bidi.pages;

import io.qameta.allure.Allure;
import org.openqa.selenium.WebDriver;
import showcase.bidi.support.Config;

/** Morpho Market's catalog, where the purchase begins. */
public final class CatalogPage extends Page {
    public CatalogPage(WebDriver driver) {
        super(driver);
    }

    /**
     * The store as a new browser sees it: empty cart, no orders, no code used.
     * SHOP_BUGS plants bugs by name (demo-app/shop/store.js), to see the tests fail.
     */
    public CatalogPage open() {
        String bugs = System.getenv("SHOP_BUGS");
        String path = "shop/index.html" + (bugs == null || bugs.isBlank() ? "" : "?bugs=" + bugs);
        Allure.step("Open Morpho Market", () -> driver.get(Config.demoUrl() + path));
        return waitUntilShown();
    }

    public CatalogPage waitUntilShown() {
        visible(testId("catalogList"));
        return this;
    }

    public ProductPage openProduct(String product, String title) {
        click("product_" + product);
        expectText("productTitle", title);
        return new ProductPage(driver);
    }
}
