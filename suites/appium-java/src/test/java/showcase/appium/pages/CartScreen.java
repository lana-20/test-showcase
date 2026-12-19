package showcase.appium.pages;

import io.appium.java_client.AppiumBy;
import io.appium.java_client.android.AndroidDriver;
import io.qameta.allure.Allure;
import org.openqa.selenium.By;
import org.openqa.selenium.support.ui.ExpectedConditions;

/** The cart: its lines, the discount code and the totals. */
public final class CartScreen extends Screen {
    /** The store's own dialog: its question is the one text that starts this way. */
    private static final By QUESTION =
            AppiumBy.androidUIAutomator("new UiSelector().textMatches(\"Remove .+\\\\?\")");

    public CartScreen(AndroidDriver driver) {
        super(driver);
    }

    public void applyCode(String code) {
        Allure.step("Apply the code " + code, () -> {
            type("codeField", code);
            tap("applyCode");
        });
    }

    public void expectCodeMessage(String message) {
        expectText("codeMessage", message);
    }

    public void expectNoDiscount() {
        wait.until(ExpectedConditions.invisibilityOfElementLocated(rid("sumDiscount")));
    }

    /** Press the line's minus; at one left, the store asks first. Returns what it asks. */
    public String takeOneOff(String product) {
        return Allure.step("Take one " + product + " off", () -> {
            tap("lineMinus_" + product);
            return textOf(QUESTION);
        });
    }

    public void cancelRemoval() {
        tap("removeCancel");
    }

    public void confirmRemoval() {
        tap("removeConfirm");
    }

    public void expectQuantity(String product, int quantity) {
        expectText("lineQty_" + product, String.valueOf(quantity));
    }

    public void expectEmpty() {
        visible(rid("emptyCart"));
        wait.until(ExpectedConditions.attributeToBe(rid("checkoutBtn"), "enabled", "false"));
    }

    public CheckoutScreens checkout() {
        tap("checkoutBtn");
        return new CheckoutScreens(driver);
    }
}
