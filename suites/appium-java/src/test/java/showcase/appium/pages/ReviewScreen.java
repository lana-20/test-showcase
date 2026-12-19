package showcase.appium.pages;

import io.appium.java_client.AppiumBy;
import io.appium.java_client.android.AndroidDriver;
import java.util.Map;

/** The order before it is placed: every amount, and Place order. */
public final class ReviewScreen extends Screen {
    private static final Map<String, String> SUMMARY = Map.of(
            "merchandise", "sumMerch", "discount", "sumDiscount", "shipping", "sumShipping",
            "tax", "sumTax", "total", "sumTotal");

    public ReviewScreen(AndroidDriver driver) {
        super(driver);
    }

    /** Each amount by name, as the store prints it: total, $69.23. */
    public void expectSummary(Map<String, String> amounts) {
        amounts.forEach((name, amount) -> {
            scrollTo(AppiumBy.androidUIAutomator("new UiSelector().scrollable(true)"), SUMMARY.get(name));
            expectText(SUMMARY.get(name), amount);
        });
    }

    public ConfirmationScreen placeOrder() {
        tap("placeOrder");
        return new ConfirmationScreen(driver);
    }

    public void expectPaymentError(String message) {
        expectText("paymentError", message);
    }
}
