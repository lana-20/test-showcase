package showcase.bidi.pages;

import io.qameta.allure.Allure;
import org.openqa.selenium.WebDriver;

/** Morpho Market's catalog, where every store test begins. */
public final class StoreCatalogPage extends StorePage {
    public StoreCatalogPage(WebDriver driver) {
        super(driver);
    }

    /**
     * The store as a new browser sees it: empty cart, no orders, no code used.
     * SHOP_BUGS plants bugs by name (demo-app/shop/store.js), to see the tests fail.
     */
    public StoreCatalogPage open() {
        String bugs = System.getenv("SHOP_BUGS");
        String path = "shop/index.html" + (bugs == null || bugs.isBlank() ? "" : "?bugs=" + bugs);
        Allure.step("Open Morpho Market", () -> driver.get(url(path)));
        return waitUntilShown();
    }

    public StoreCatalogPage waitUntilShown() {
        visible(testId("catalogList"));
        return this;
    }

    public void search(String text) {
        fill("searchField", text);
    }

    public void expectResultCount(String text) {
        expectText("resultCount", text);
    }

    public ProductPage openProduct(String product, String title) {
        click("product_" + product);
        expectText("productTitle", title);
        return new ProductPage(driver);
    }
}
