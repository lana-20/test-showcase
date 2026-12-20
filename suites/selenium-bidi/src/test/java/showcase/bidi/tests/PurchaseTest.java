package showcase.bidi.tests;

import io.qameta.allure.Allure;
import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.openqa.selenium.remote.RemoteWebDriver;
import showcase.bidi.pages.CartPage;
import showcase.bidi.pages.CatalogPage;
import showcase.bidi.pages.CheckoutPages;
import showcase.bidi.pages.ConfirmationPage;
import showcase.bidi.pages.ProductPage;
import showcase.bidi.pages.ReviewPage;
import showcase.bidi.support.BrowserSession;
import showcase.bidi.support.ConsoleGuardExtension;
import showcase.bidi.support.Purchase;

/**
 * The purchase, end to end, over a WebDriver BiDi session. Every suite runs
 * this test: its steps, inputs and expected texts come from
 * suites/common/purchase.json. The BiDi console guard watches the whole of it.
 */
@Epic("Morpho Market web store")
@Feature("Purchase")
@ExtendWith({BrowserSession.class, ConsoleGuardExtension.class}) // in this order: the guard checks before the session quits
class PurchaseTest {
    private static final Purchase PURCHASE = Purchase.load();

    @Test
    @DisplayName("two tees and a mug are bought with a discount code")
    void two_tees_and_a_mug_are_bought_with_a_discount_code(RemoteWebDriver driver) {
        Allure.label("tag", PURCHASE.tag());
        Purchase.Input order = PURCHASE.input();
        Purchase.Expected expected = PURCHASE.expected();
        Purchase.Item tee = order.items().get(0);
        Purchase.Item mug = order.items().get(1);

        CatalogPage catalog = Allure.step("Given the store is open with an empty cart", () ->
                new CatalogPage(driver).open());
        ProductPage teePage = Allure.step("When the Logo Tee is opened", () -> catalog.openProduct(tee.product(), tee.title()));
        Allure.step("And 2 in size M are added to the cart", () -> {
            teePage.addToCart(tee.size(), tee.quantity());
        });
        Allure.step("And the catalog is opened again", () -> {
            teePage.backToCatalog();
        });
        ProductPage mugPage = Allure.step("And the Wait For It Mug is opened", () ->
                catalog.openProduct(mug.product(), mug.title()));
        Allure.step("And 1 is added to the cart", () -> {
            mugPage.addToCart(mug.quantity());
        });
        CartPage cart = Allure.step("Then the cart shows 3 items", () -> {
            CartPage opened = mugPage.viewCart();
            opened.expectCartCount(expected.cartCount());
            return opened;
        });
        Allure.step("When the code WELCOME10 is applied", () -> {
            cart.applyCode(order.code());
            cart.expectCodeMessage(expected.codeMessage());
        });
        CheckoutPages checkout = Allure.step("And standard delivery is chosen at checkout", () ->
                cart.checkout().chooseDelivery(order.delivery()));
        Allure.step("And the delivery address is entered", () -> checkout.enterAddress(order.address()));
        ReviewPage review = Allure.step("And the approved test card is entered", () -> checkout.payWith(order.card()));
        Allure.step("Then every line of the order summary is right", () -> review.expectSummary(expected.summary()));
        ConfirmationPage confirmation = Allure.step("When the order is placed", review::placeOrder);
        Allure.step("Then the order is confirmed and the cart is empty", () -> {
            confirmation.expectPlaced(expected.orderNumber(), expected.total());
            confirmation.expectCartCount(0);
        });
        Allure.step("And the order is listed in Orders", () -> confirmation.openOrders().expectOnly(expected.orderNumber()));
    }
}
