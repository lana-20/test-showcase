package showcase.bidi.pages;

import java.util.Map;
import org.openqa.selenium.WebDriver;

public final class ReviewPage extends Page {
    public ReviewPage(WebDriver driver) {
        super(driver);
    }

    public void expectSummary(Map<String, String> amounts) {
        expectText("sumMerch", amounts.get("merchandise"));
        expectText("sumDiscount", amounts.get("discount"));
        expectText("sumShipping", amounts.get("shipping"));
        expectText("sumTax", amounts.get("tax"));
        expectText("sumTotal", amounts.get("total"));
    }

    public void expectPaymentError(String message) {
        expectText("paymentError", message);
    }

    public ConfirmationPage placeOrder() {
        click("placeOrder");
        return new ConfirmationPage(driver);
    }
}
