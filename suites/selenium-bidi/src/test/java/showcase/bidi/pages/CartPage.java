package showcase.bidi.pages;

import org.openqa.selenium.WebDriver;

public final class CartPage extends Page {
    public CartPage(WebDriver driver) {
        super(driver);
    }

    public void applyCode(String code) {
        fill("codeField", code);
        click("applyCode");
    }

    public void expectCodeMessage(String message) {
        expectText("codeMessage", message);
    }

    public CheckoutPages checkout() {
        click("checkoutBtn");
        return new CheckoutPages(driver);
    }
}
