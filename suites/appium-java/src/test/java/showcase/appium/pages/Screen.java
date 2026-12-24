package showcase.appium.pages;

import io.appium.java_client.AppiumBy;
import io.appium.java_client.android.AndroidDriver;
import io.qameta.allure.Allure;
import java.time.Duration;
import java.util.Map;
import java.util.concurrent.atomic.AtomicReference;
import org.openqa.selenium.By;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;
import showcase.appium.support.Config;

/**
 * Shared helpers: explicit waits only, never sleeps. The store's testIDs reach
 * Android as bare resource-ids ("addToCart"), which AppiumBy.id does not find
 * (it looks for "package:id/addToCart"), so elements are found with
 * UiAutomator's resourceId().
 */
public abstract class Screen {
    protected final AndroidDriver driver;
    protected final WebDriverWait wait;

    protected Screen(AndroidDriver driver) {
        this.driver = driver;
        this.wait = new WebDriverWait(driver, Config.explicitWait());
    }

    protected static By rid(String resourceId) {
        return AppiumBy.androidUIAutomator("new UiSelector().resourceId(\"" + resourceId + "\")");
    }

    protected WebElement visible(By locator) {
        return wait.until(ExpectedConditions.visibilityOfElementLocated(locator));
    }

    protected WebElement clickable(By locator) {
        return wait.until(ExpectedConditions.elementToBeClickable(locator));
    }

    protected void tap(String resourceId) {
        Allure.step("Tap " + resourceId, () -> clickable(rid(resourceId)).click());
    }

    protected void type(String resourceId, String text) {
        Allure.step("Type \"" + text + "\" into " + resourceId, () -> visible(rid(resourceId)).sendKeys(text));
    }

    /** Wait until the element reads exactly {@code text}: the app shows an outcome a moment later. */
    protected void expectText(String resourceId, String text) {
        expectText(resourceId, text, Config.explicitWait());
    }

    protected void expectText(String resourceId, String text, Duration timeout) {
        Allure.step("Wait for " + resourceId + " to read \"" + text + "\"", () ->
                new WebDriverWait(driver, timeout).until(ExpectedConditions.textToBe(rid(resourceId), text)));
    }

    /**
     * Scroll {@code list} until the element with this resource-id is in view, turning around at each end: where
     * a scroll changes nothing on the screen. scrollGesture's own answer is no use for that: in this Compose list it
     * says "the end" after every scroll, and UiScrollable has stopped halfway down.
     */
    protected void scrollTo(By list, String resourceId) {
        Allure.step("Scroll to " + resourceId, () -> {
            var direction = new AtomicReference<>("down");
            new WebDriverWait(driver, Duration.ofSeconds(60)).until(d -> {
                if (!driver.findElements(rid(resourceId)).isEmpty()) return true;
                var before = driver.getPageSource();
                var area = driver.findElement(list).getRect();
                driver.executeScript("mobile: scrollGesture", Map.of(
                        "left", area.x + area.width / 10, "top", area.y + area.height / 10,   // a drag from the very edge moves nothing
                        "width", area.width * 8 / 10, "height", area.height * 8 / 10,
                        "direction", direction.get(), "percent", 0.6));
                if (driver.getPageSource().equals(before)) direction.updateAndGet(way -> way.equals("down") ? "up" : "down");
                return false;
            });
        });
    }

    /** The Cart tab says its count in its label, as a screen reader reads it. */
    public void expectCartCount(int count) {
        visible(AppiumBy.accessibilityId("Cart, " + count + (count == 1 ? " item" : " items")));
    }

    protected void expectDisabled(String resourceId) {
        By button = rid(resourceId);
        Allure.step("Wait for " + resourceId + " to be disabled", () ->
                wait.until(d -> !d.findElement(button).isEnabled()));
    }

    /** The tab, not the notice's View cart: the notice leaves after a moment. */
    public CartScreen viewCart() {
        tap("tab_cart");
        visible(rid("cartList"));
        return new CartScreen(driver);
    }

    public OrdersScreen openOrders() {
        tap("tab_orders");
        return new OrdersScreen(driver);
    }
}
