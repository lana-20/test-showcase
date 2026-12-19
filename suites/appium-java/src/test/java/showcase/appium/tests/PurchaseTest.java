package showcase.appium.tests;

import io.qameta.allure.Allure;
import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import java.util.Map;
import org.junit.jupiter.api.Test;
import showcase.appium.pages.CartScreen;
import showcase.appium.pages.CatalogScreen;
import showcase.appium.pages.CheckoutScreens;
import showcase.appium.pages.ConfirmationScreen;
import showcase.appium.pages.ProductScreen;
import showcase.appium.pages.ReviewScreen;
import showcase.appium.support.BaseTest;
import showcase.appium.support.Purchase;

/**
 * The purchase, end to end, and a payment that is refused. The first test is
 * the one every suite runs: its steps, inputs and expected texts come
 * from suites/common/purchase.json.
 */
@Epic("Morpho Market on Android")
@Feature("Purchase")
class PurchaseTest extends BaseTest {
    private static final Purchase PURCHASE = Purchase.load();

    @Test
    void two_tees_and_a_mug_are_bought_with_a_discount_code() {
        Allure.getLifecycle().updateTest(result -> result.setName(PURCHASE.test()));
        Allure.label("tag", PURCHASE.tag());
        Purchase.Input order = PURCHASE.input();
        Purchase.Expected expected = PURCHASE.expected();
        Purchase.Item tee = order.items().get(0);
        Purchase.Item mug = order.items().get(1);

        CatalogScreen catalog = Allure.step("Open the store with an empty cart", () ->
                new CatalogScreen(driver).launchFresh());
        ProductScreen teePage = Allure.step("Open the Logo Tee", () ->
                catalog.openProduct(tee.product()).expectTitle(tee.title()));
        Allure.step("Choose size M and quantity 2, and add to the cart", () -> {
            teePage.addToCart(tee.size(), tee.quantity());
        });
        Allure.step("Go back to the catalog", () -> {
            teePage.backToCatalog();
        });
        ProductScreen mugPage = Allure.step("Open the Wait For It Mug", () ->
                catalog.openProduct(mug.product()).expectTitle(mug.title()));
        Allure.step("Add one to the cart", () -> {
            mugPage.addToCart(mug.quantity());
        });
        CartScreen cart = Allure.step("Open the cart and see 3 items", () -> {
            CartScreen opened = mugPage.viewCart();
            opened.expectCartCount(expected.cartCount());
            return opened;
        });
        Allure.step("Apply the code WELCOME10", () -> {
            cart.applyCode(order.code());
            cart.expectCodeMessage(expected.codeMessage());
        });
        CheckoutScreens checkout = Allure.step("Check out with standard delivery", () ->
                cart.checkout().chooseDelivery(order.delivery()));
        Allure.step("Enter the delivery address", () -> checkout.enterAddress(order.address()));
        ReviewScreen review = Allure.step("Pay with the approved test card", () -> checkout.payWith(order.card()));
        Allure.step("Check every line of the order summary", () -> review.expectSummary(expected.summary()));
        ConfirmationScreen confirmation = Allure.step("Place the order", review::placeOrder);
        Allure.step("See the order confirmed and the cart empty", () -> {
            confirmation.expectPlaced(expected.orderNumber(), expected.total());
            confirmation.expectCartCount(0);
        });
        Allure.step("Find the order in Orders", () -> confirmation.openOrders().expectOnly(expected.orderNumber()));
    }

    @Test
    void declined_card_places_no_order() {
        CheckoutScreens checkout = new CatalogScreen(driver).launchFresh()
                .openProduct("mug").addToCart(1).viewCart().checkout().chooseDelivery("pickup");
        Map<String, String> address = PURCHASE.input().address();
        checkout.enterPickupContact(address.get("name"), address.get("email"));
        ReviewScreen review = checkout.payWith(Map.of("number", "4000 0000 0000 0002",
                "expiry", "12/30", "cvc", "123", "name", address.get("name")));
        review.placeOrder();
        review.expectPaymentError("Your card was declined.");
        review.expectCartCount(1);
        review.openOrders().expectNone();
    }
}
