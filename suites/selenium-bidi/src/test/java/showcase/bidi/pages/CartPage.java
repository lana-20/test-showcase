package showcase.bidi.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.ExpectedConditions;

public final class CartPage extends StorePage {
    private static final By QUESTION = By.cssSelector("dialog[open] h2");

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

    public void expectNoDiscount() {
        wait.until(ExpectedConditions.invisibilityOfElementLocated(testId("sumDiscount")));
    }

    /** Press the line's minus; at one left, the store asks first. */
    public void takeOneOff(String product) {
        click("lineMinus_" + product);
    }

    public void expectQuestion(String question) {
        waitForText(QUESTION, question);
    }

    public void cancel() {
        click("removeCancel");
    }

    public void remove() {
        click("removeConfirm");
    }

    public void expectQuantity(String product, int quantity) {
        expectText("lineQty_" + product, String.valueOf(quantity));
    }

    public void expectEmpty() {
        visible(testId("emptyCart"));
        wait.until(ExpectedConditions.not(ExpectedConditions.elementToBeClickable(testId("checkoutBtn"))));
        expectCartCount(0);
    }

    public CheckoutPages checkout() {
        click("checkoutBtn");
        return new CheckoutPages(driver);
    }
}
