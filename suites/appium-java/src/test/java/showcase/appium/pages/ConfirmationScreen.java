package showcase.appium.pages;

import io.appium.java_client.android.AndroidDriver;
import java.time.Duration;

public final class ConfirmationScreen extends Screen {
    public ConfirmationScreen(AndroidDriver driver) {
        super(driver);
    }

    /** Placing takes a moment: wait, never sleep. */
    public void expectPlaced(String number, String total) {
        expectText("orderNumber", "Order " + number + " placed", Duration.ofSeconds(20));
        expectText("confirmTotal", total);
    }
}
