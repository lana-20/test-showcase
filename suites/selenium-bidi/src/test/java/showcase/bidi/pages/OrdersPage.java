package showcase.bidi.pages;

import org.openqa.selenium.WebDriver;

public final class OrdersPage extends StorePage {
    public OrdersPage(WebDriver driver) {
        super(driver);
    }

    public void expectOnly(String number) {
        expectText("orderCount", "1 order");
        visible(testId("order_" + number));
    }

    public void expectNone() {
        visible(testId("noOrders"));
    }
}
