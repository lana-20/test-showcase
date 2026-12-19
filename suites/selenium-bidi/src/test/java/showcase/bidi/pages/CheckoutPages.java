package showcase.bidi.pages;

import java.util.Map;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.Select;

/** Delivery, then the address, then payment. */
public final class CheckoutPages extends StorePage {
    public CheckoutPages(WebDriver driver) {
        super(driver);
    }

    public CheckoutPages chooseDelivery(String method) {
        click("ship_" + method);
        click("continueDelivery");
        return this;
    }

    public void enterAddress(Map<String, String> to) {
        for (String field : new String[] {"name", "street", "city", "zip", "email"}) {
            fill("field_" + field, to.get(field));
        }
        new Select(visible(testId("statePicker"))).selectByValue(to.get("state"));
        click("continueBtn");
    }

    public void submitAddressWithOnlyZip(String zip) {
        fill("field_zip", zip);
        click("continueBtn");
    }

    public void expectFieldError(String field, String message) {
        expectText("error_" + field, message);
    }

    public ReviewPage payWith(Map<String, String> card) {
        fill("field_cardNumber", card.get("number"));
        fill("field_cardExpiry", card.get("expiry"));
        fill("field_cardCvc", card.get("cvc"));
        fill("field_cardName", card.get("name"));
        click("continuePayment");
        visible(testId("placeOrder"));
        return new ReviewPage(driver);
    }
}
