package showcase.appium.pages;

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

    public CheckoutScreens checkout() {
        tap("checkoutBtn");
        return new CheckoutScreens(driver);
    }
}
