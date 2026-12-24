package showcase.appium.pages;

import io.appium.java_client.android.AndroidDriver;
import java.time.Duration;

public final class ConfirmationScreen extends Screen {
    public ConfirmationScreen(AndroidDriver driver) {
        super(driver);
    }

    public void expectPlaced(String number, String total) {
        expectNumber(number);
        expectText("confirmTotal", total);
    }

    /** Placing takes a moment: wait, never sleep. */
    public void expectNumber(String number) {
        expectText("orderNumber", "Order " + number + " placed", Duration.ofSeconds(20));
    }

    public CatalogScreen keepShopping() {
        tap("keepShopping");
        return new CatalogScreen(driver).waitShown();
    }
}
