package showcase.bidi.pages;

import java.util.Map;
import org.openqa.selenium.WebDriver;

public final class ReviewPage extends StorePage {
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

    public ConfirmationPage placeOrder() {
        click("placeOrder");
        return new ConfirmationPage(driver);
    }

    public void expectDeclined(String message) {
        expectText("paymentError", message);
    }
}
