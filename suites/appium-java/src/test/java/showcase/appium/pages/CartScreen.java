package showcase.appium.pages;

import io.appium.java_client.AppiumBy;
import io.appium.java_client.android.AndroidDriver;
import io.qameta.allure.Allure;

/** The cart: its lines, the discount code and the totals. */
public final class CartScreen extends Screen {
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

    public void expectTotal(String amount) {
        scrollTo(AppiumBy.androidUIAutomator("new UiSelector().scrollable(true)"), "sumTotal");
        expectText("sumTotal", amount);
    }

    public void expectQuantity(String product, int quantity) {
        expectText("lineQty_" + product, String.valueOf(quantity));
    }

    public void expectNoMore(String product) {
        expectDisabled("linePlus_" + product);
    }

    /** Taking one from a line of one asks first. */
    public void removeLast(String product) {
        tap("lineMinus_" + product);
        tap("removeConfirm");
    }

    public void expectEmpty(String message) {
        expectText("emptyCart", message);
    }

    public CheckoutScreens checkout() {
        tap("checkoutBtn");
        return new CheckoutScreens(driver);
    }
}
