package showcase.bidi.tests;

import io.qameta.allure.Allure;
import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import java.util.HashMap;
import java.util.Map;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.openqa.selenium.remote.RemoteWebDriver;
import showcase.bidi.pages.CartPage;
import showcase.bidi.pages.CheckoutPages;
import showcase.bidi.pages.ConfirmationPage;
import showcase.bidi.pages.ProductPage;
import showcase.bidi.pages.ReviewPage;
import showcase.bidi.pages.StoreCatalogPage;
import showcase.bidi.support.CrossBrowser;
import showcase.bidi.support.Purchase;

/**
 * The Morpho Market store tests every web suite runs, here on each browser of
 * the Grid: the purchase, whose steps, inputs and expected texts come from
 * suites/common/purchase.json, then one store behavior per test. The BiDi
 * console guard watches all of them.
 */
@CrossBrowser
@Epic("Morpho Market web store")
@Feature("Store")
class StoreTest {
    private static final Purchase PURCHASE = Purchase.load();
    private static final String MUG = "Wait For It Mug";

    @Test
    @DisplayName("two tees and a mug are bought with a discount code")
    void purchase(RemoteWebDriver driver) {
        Allure.label("tag", PURCHASE.tag());
        Purchase.Input order = PURCHASE.input();
        Purchase.Expected expected = PURCHASE.expected();
        Purchase.Item tee = order.items().get(0);
        Purchase.Item mug = order.items().get(1);

        StoreCatalogPage catalog = Allure.step("Open the store with an empty cart", () ->
                new StoreCatalogPage(driver).open());
        ProductPage teePage = Allure.step("Open the Logo Tee", () -> catalog.openProduct(tee.product(), tee.title()));
        Allure.step("Choose size M and quantity 2, and add to the cart", () -> {
            teePage.addToCart(tee.size(), tee.quantity());
        });
        Allure.step("Go back to the catalog", () -> {
            teePage.backToCatalog();
        });
        ProductPage mugPage = Allure.step("Open the Wait For It Mug", () ->
                catalog.openProduct(mug.product(), mug.title()));
        Allure.step("Add one to the cart", () -> {
            mugPage.addToCart(mug.quantity());
        });
        CartPage cart = Allure.step("Open the cart and see 3 items", () -> {
            CartPage opened = mugPage.viewCart();
            opened.expectCartCount(expected.cartCount());
            return opened;
        });
        Allure.step("Apply the code WELCOME10", () -> {
            cart.applyCode(order.code());
            cart.expectCodeMessage(expected.codeMessage());
        });
        CheckoutPages checkout = Allure.step("Check out with standard delivery", () ->
                cart.checkout().chooseDelivery(order.delivery()));
        Allure.step("Enter the delivery address", () -> checkout.enterAddress(order.address()));
        ReviewPage review = Allure.step("Pay with the approved test card", () -> checkout.payWith(order.card()));
        Allure.step("Check every line of the order summary", () -> review.expectSummary(expected.summary()));
        ConfirmationPage confirmation = Allure.step("Place the order", review::placeOrder);
        Allure.step("See the order confirmed and the cart empty", () -> {
            confirmation.expectPlaced(expected.orderNumber(), expected.total());
            confirmation.expectCartCount(0);
        });
        Allure.step("Find the order in Orders", () -> confirmation.openOrders().expectOnly(expected.orderNumber()));
    }

    @Test
    @DisplayName("a search finds a product by part of its name")
    void search(RemoteWebDriver driver) {
        StoreCatalogPage catalog = new StoreCatalogPage(driver).open();
        catalog.expectResultCount("13 items");
        catalog.search("mug");
        catalog.expectResultCount("1 item");
        catalog.openProduct("mug", MUG);
    }

    @Test
    @DisplayName("a refused code says why and takes nothing off")
    void refused_code(RemoteWebDriver driver) {
        CartPage cart = cartWithAMug(driver);
        cart.applyCode("EXPIRED20");
        cart.expectCodeMessage("That code has expired.");
        cart.expectNoDiscount();
    }

    @Test
    @DisplayName("removing the last item asks first")
    void remove_last_item(RemoteWebDriver driver) {
        CartPage cart = cartWithAMug(driver);
        cart.takeOneOff("mug");
        cart.expectQuestion("Remove Wait For It Mug?");
        cart.cancel();
        cart.expectQuantity("mug", 1);
        cart.takeOneOff("mug");
        cart.remove();
        cart.expectEmpty();
    }

    @Test
    @DisplayName("the address form says what is missing")
    void address_errors(RemoteWebDriver driver) {
        CheckoutPages checkout = cartWithAMug(driver).checkout().chooseDelivery("standard");
        checkout.submitAddressWithOnlyZip("123");
        checkout.expectFieldError("name", "Enter your name.");
        checkout.expectFieldError("state", "Choose a state.");
        checkout.expectFieldError("zip", "Enter a 5-digit ZIP code.");
    }

    @Test
    @DisplayName("a declined card places no order")
    void declined_card(RemoteWebDriver driver) {
        CheckoutPages checkout = cartWithAMug(driver).checkout().chooseDelivery("standard");
        checkout.enterAddress(PURCHASE.input().address());
        Map<String, String> declined = new HashMap<>(PURCHASE.input().card());
        declined.put("number", "4000 0000 0000 0002");
        ReviewPage review = checkout.payWith(declined);
        review.placeOrder();
        review.expectDeclined("Your card was declined.");
        review.expectCartCount(1);
        review.openOrders().expectNone();
    }

    private static CartPage cartWithAMug(RemoteWebDriver driver) {
        return new StoreCatalogPage(driver).open().openProduct("mug", MUG).addToCart(1).viewCart();
    }
}
