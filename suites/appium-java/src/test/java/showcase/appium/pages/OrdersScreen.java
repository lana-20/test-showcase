package showcase.appium.pages;

import io.appium.java_client.android.AndroidDriver;

public final class OrdersScreen extends Screen {
    public OrdersScreen(AndroidDriver driver) {
        super(driver);
    }

    public void expectNone() {
        visible(rid("noOrders"));
    }

    public void expectOnly(String number) {
        expectText("orderCount", "1 order");
        visible(rid("order_" + number));
    }
}
