package showcase.bidi.pages;

import io.qameta.allure.Allure;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.ExpectedConditions;

/**
 * Shared by the Morpho Market page objects. Every action waits for its element,
 * and every expect method waits until the page shows exactly that text.
 */
public abstract class StorePage extends Page {
    protected StorePage(WebDriver driver) {
        super(driver);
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
        waitForText(testId(testId), text);
    }

    /** The Cart link says its count in its name, as a screen reader reads it. */
    public void expectCartCount(int count) {
        String name = "Cart, " + count + (count == 1 ? " item" : " items");
        Allure.step("The Cart link reads \"" + name + "\"", () ->
                wait.until(ExpectedConditions.attributeToBe(testId("tab_cart"), "aria-label", name)));
    }

    public OrdersPage openOrders() {
        click("tab_orders");
        return new OrdersPage(driver);
    }
}
