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

    public void expectTotal(String amount) {
        expectText("sumTotal", amount);
    }

    public void expectQuantity(String product, int quantity) {
        expectText("lineQty_" + product, String.valueOf(quantity));
    }

    public void expectNoMore(String product) {
        expectDisabled("linePlus_" + product);
    }

    /** Taking one from a line of one asks first. */
    public void removeLast(String product) {
        click("lineMinus_" + product);
        click("removeConfirm");
    }

    public void expectEmpty(String message) {
        expectText("emptyCart", message);
    }

    public CheckoutPages checkout() {
        click("checkoutBtn");
        return new CheckoutPages(driver);
    }
}
