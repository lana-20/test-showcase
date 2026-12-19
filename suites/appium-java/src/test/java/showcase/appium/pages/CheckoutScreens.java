package showcase.appium.pages;

import io.appium.java_client.android.AndroidDriver;
import io.qameta.allure.Allure;
import java.util.Map;

/** Delivery, then the address, then payment. */
public final class CheckoutScreens extends Screen {
    public CheckoutScreens(AndroidDriver driver) {
        super(driver);
    }

    /** standard, express or pickup. */
    public CheckoutScreens chooseDelivery(String method) {
        Allure.step("Delivery: " + method, () -> {
            tap("ship_" + method);
            tap("continueDelivery");
        });
        return this;
    }

    public void enterAddress(Map<String, String> to) {
        Allure.step("Ship to " + to.get("name") + ", " + to.get("city") + ", " + to.get("state"), () -> {
            type("field_name", to.get("name"));
            type("field_street", to.get("street"));
            type("field_city", to.get("city"));
            tap("statePicker");
            tap("state_" + to.get("state"));
            type("field_zip", to.get("zip"));
            type("field_email", to.get("email"));
            submitAddress();
        });
    }

    public void enterPickupContact(String name, String email) {
        Allure.step("Pickup for " + name, () -> {
            type("field_name", name);
            type("field_email", email);
            submitAddress();
        });
    }

    public void submitAddressWithOnlyZip(String zip) {
        Allure.step("Continue with only the ZIP code " + zip, () -> {
            type("field_zip", zip);
            submitAddress();
        });
    }

    public void expectFieldError(String field, String message) {
        expectText("error_" + field, message);
    }

    public ReviewScreen payWith(Map<String, String> card) {
        String number = card.get("number");
        Allure.step("Pay with the card ending " + number.substring(number.length() - 4), () -> {
            type("field_cardNumber", number);
            type("field_cardExpiry", card.get("expiry"));
            type("field_cardCvc", card.get("cvc"));
            type("field_cardName", card.get("name"));
            driver.hideKeyboard();
            tap("continuePayment");
            visible(rid("placeOrder"));
        });
        return new ReviewScreen(driver);
    }

    /** The keyboard covers Continue on the long form, so put it away first. */
    private void submitAddress() {
        driver.hideKeyboard();
        tap("continueBtn");
    }
}
