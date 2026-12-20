package showcase.bidi.pages;

import org.openqa.selenium.WebDriver;

public final class ConfirmationPage extends Page {
    public ConfirmationPage(WebDriver driver) {
        super(driver);
    }

    public void expectPlaced(String number, String total) {
        expectText("orderNumber", "Order " + number + " placed");
        expectText("confirmTotal", total);
    }
}
