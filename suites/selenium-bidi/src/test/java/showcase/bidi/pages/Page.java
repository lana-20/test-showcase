package showcase.bidi.pages;

import io.qameta.allure.Allure;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;
import showcase.bidi.support.Config;

/**
 * Shared by the Morpho Market page objects: test-id locators and explicit
 * waits. Every action waits for its element, and every expect method waits
 * until the page shows exactly that text.
 */
public abstract class Page {
    protected final WebDriver driver;
    protected final WebDriverWait wait;

    protected Page(WebDriver driver) {
        this.driver = driver;
        this.wait = new WebDriverWait(driver, Config.timeout());
    }

    protected static By testId(String id) {
        return By.cssSelector("[data-testid='" + id + "']");
    }

    protected WebElement visible(By locator) {
        return wait.until(ExpectedConditions.visibilityOfElementLocated(locator));
    }

    protected void click(String testId) {
        Allure.step("Click " + testId, () -> wait.until(ExpectedConditions.elementToBeClickable(testId(testId))).click());
    }

    protected void fill(String testId, String text) {
        Allure.step("Fill " + testId, () -> {
            var field = visible(testId(testId));
            field.clear();
            field.sendKeys(text);
        });
    }

    protected void expectText(String testId, String text) {
        By locator = testId(testId);
        Allure.step("Wait for \"" + text + "\"", () -> {
            wait.withMessage(() -> "text of " + locator + " was \"" + driver.findElement(locator).getText() + "\"")
                    .until(ExpectedConditions.textToBe(locator, text));
        });
    }

    /** The Cart link says its count in its name, as a screen reader reads it. */
    public void expectCartCount(int count) {
        String name = "Cart, " + count + (count == 1 ? " item" : " items");
        Allure.step("The Cart link reads \"" + name + "\"", () ->
                wait.until(ExpectedConditions.attributeToBe(testId("tab_cart"), "aria-label", name)));
    }

    protected void expectDisabled(String testId) {
        By button = testId(testId);
        Allure.step("Wait for " + testId + " to be disabled", () ->
                wait.until(d -> !d.findElement(button).isEnabled()));
    }

    /** The cart, from any page. */
    public CartPage viewCart() {
        click("tab_cart");
        visible(testId("cartList"));
        return new CartPage(driver);
    }

    public OrdersPage openOrders() {
        click("tab_orders");
        return new OrdersPage(driver);
    }
}
