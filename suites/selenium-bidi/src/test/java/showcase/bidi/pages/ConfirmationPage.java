package showcase.bidi.pages;

import org.openqa.selenium.WebDriver;

public final class ConfirmationPage extends Page {
    public ConfirmationPage(WebDriver driver) {
        super(driver);
    }

    public void expectPlaced(String number, String total) {
        expectNumber(number);
        expectText("confirmTotal", total);
    }

    /** The order went through, under this number. */
    public void expectNumber(String number) {
        expectText("orderNumber", "Order " + number + " placed");
    }

    public CatalogPage keepShopping() {
        click("keepShopping");
        return new CatalogPage(driver).waitUntilShown();
    }
}
