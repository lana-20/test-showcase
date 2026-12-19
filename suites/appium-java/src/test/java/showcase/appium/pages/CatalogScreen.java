package showcase.appium.pages;

import io.appium.java_client.android.AndroidDriver;
import io.qameta.allure.Allure;
import java.util.Map;
import showcase.appium.support.DriverFactory;

/** Morpho Market's catalog: a list of products, each opened by its id ("tee" opens product_tee). */
public final class CatalogScreen extends Screen {
    public CatalogScreen(AndroidDriver driver) {
        super(driver);
    }

    /** The store as a fresh install shows it: empty cart, no orders, no code used. */
    public CatalogScreen launchFresh() {
        Allure.step("Launch Morpho Market with its data cleared", () -> {
            driver.executeScript("mobile: clearApp", Map.of("appId", DriverFactory.APP_PACKAGE));
            driver.activateApp(DriverFactory.APP_PACKAGE);
        });
        return waitShown();
    }

    public CatalogScreen waitShown() {
        visible(rid("catalogList"));
        return this;
    }

    public boolean lists(String product) {
        return visible(rid("product_" + product)).isDisplayed();
    }

    public ProductScreen openProduct(String product) {
        scrollTo(rid("catalogList"), "product_" + product);
        tap("product_" + product);
        return new ProductScreen(driver);
    }
}
