package showcase.bidi.tests;

import io.qameta.allure.Allure;
import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import java.util.HashMap;
import java.util.List;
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
import showcase.bidi.support.StoreScenario;

/**
 * The Morpho Market store tests every web suite runs, here on each browser of
 * the Grid: the purchase, then one store behavior per test. Their steps, inputs
 * and expected texts come from suites/common. The BiDi console guard watches
 * all of them.
 */
@CrossBrowser
@Epic("Morpho Market web store")
@Feature("Store")
class StoreTest {
    private static final Purchase PURCHASE = Purchase.load();
    private static final Purchase.Item MUG = PURCHASE.input().items().get(1);

    @Test
    @DisplayName("two tees and a mug are bought with a discount code")
    void purchase(RemoteWebDriver driver) {
        Allure.label("tag", PURCHASE.tag());
        Purchase.Input order = PURCHASE.input();
        Purchase.Expected expected = PURCHASE.expected();
        Purchase.Item tee = order.items().get(0);

        StoreCatalogPage catalog = Allure.step("Given the store is open with an empty cart", () ->
                new StoreCatalogPage(driver).open());
        ProductPage teePage = Allure.step("When the Logo Tee is opened", () -> catalog.openProduct(tee.product(), tee.title()));
        Allure.step("And 2 in size M are added to the cart", () -> {
            teePage.addToCart(tee.size(), tee.quantity());
        });
        Allure.step("And the catalog is opened again", () -> {
            teePage.backToCatalog();
        });
        ProductPage mugPage = Allure.step("And the Wait For It Mug is opened", () ->
                catalog.openProduct(MUG.product(), MUG.title()));
        Allure.step("And 1 is added to the cart", () -> {
            mugPage.addToCart(MUG.quantity());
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
        CheckoutPages checkout = checkOut(cart);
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

    @Test
    @DisplayName("a search finds a product by part of its name")
    void search(RemoteWebDriver driver) {
        StoreScenario search = scenario("search");
        StoreCatalogPage catalog = Allure.step("Given the store is open and shows 13 items", () -> {
            StoreCatalogPage opened = new StoreCatalogPage(driver).open();
            opened.expectResultCount(search.expected().get("all"));
            return opened;
        });
        Allure.step("When mug is searched for", () -> {
            catalog.search(search.input().get("query"));
        });
        Allure.step("Then the catalog shows 1 item", () -> {
            catalog.expectResultCount(search.expected().get("found"));
        });
        Allure.step("And the Wait For It Mug can be opened", () -> {
            catalog.openProduct(MUG.product(), MUG.title());
        });
    }

    @Test
    @DisplayName("a refused code says why and takes nothing off")
    void refused_code(RemoteWebDriver driver) {
        StoreScenario refused = scenario("refusedCode");
        CartPage cart = cartWithAMug(driver);
        Allure.step("When the code EXPIRED20 is applied", () -> cart.applyCode(refused.input().get("code")));
        Allure.step("Then the store says the code has expired", () ->
                cart.expectCodeMessage(refused.expected().get("codeMessage")));
        Allure.step("And nothing is taken off", () -> cart.expectNoDiscount());
    }

    @Test
    @DisplayName("removing the last item asks first")
    void remove_last_item(RemoteWebDriver driver) {
        StoreScenario removal = scenario("removeLastItem");
        CartPage cart = cartWithAMug(driver);
        Allure.step("When the mug is taken off", () -> {
            cart.takeOneOff(MUG.product());
        });
        Allure.step("Then the store asks before removing it", () -> {
            cart.expectQuestion(removal.expected().get("question"));
        });
        Allure.step("When the question is canceled", () -> {
            cart.cancel();
        });
        Allure.step("Then the cart still has one mug", () -> {
            cart.expectQuantity(MUG.product(), 1);
        });
        Allure.step("When the mug is taken off again and that is confirmed", () -> {
            cart.takeOneOff(MUG.product());
            cart.remove();
        });
        Allure.step("Then the cart is empty", () -> cart.expectEmpty());
    }

    @Test
    @DisplayName("the address form says what is missing")
    void address_errors(RemoteWebDriver driver) {
        StoreScenario errors = scenario("addressErrors");
        CheckoutPages checkout = checkOut(cartWithAMug(driver));
        Allure.step("When the address is submitted with only the ZIP 123", () -> {
            checkout.submitAddressWithOnlyZip(errors.input().get("zip"));
        });
        Allure.step("Then the form says what is wrong with the name, the state and the ZIP", () -> {
            for (String field : List.of("name", "state", "zip")) {
                checkout.expectFieldError(field, errors.expected().get(field));
            }
        });
    }

    @Test
    @DisplayName("a declined card places no order")
    void declined_card(RemoteWebDriver driver) {
        StoreScenario declined = scenario("declinedCard");
        CheckoutPages checkout = checkOut(cartWithAMug(driver));
        Allure.step("And the delivery address is entered", () -> {
            checkout.enterAddress(PURCHASE.input().address());
        });
        ReviewPage review = Allure.step("And the declined test card is entered", () -> {
            Map<String, String> card = new HashMap<>(PURCHASE.input().card());
            card.put("number", declined.input().get("cardNumber"));
            return checkout.payWith(card);
        });
        Allure.step("When the order is placed", () -> {
            review.placeOrder();
        });
        Allure.step("Then the card is declined and the mug is still in the cart", () -> {
            review.expectDeclined(declined.expected().get("paymentError"));
            review.expectCartCount(1);
        });
        Allure.step("And no order is listed in Orders", () -> review.openOrders().expectNone());
    }

    /** The shared test's inputs and expected texts; its tag is how the check finds this one. */
    private static StoreScenario scenario(String key) {
        StoreScenario scenario = StoreScenario.load(key);
        Allure.label("tag", scenario.tag());
        return scenario;
    }

    private static CartPage cartWithAMug(RemoteWebDriver driver) {
        return Allure.step("Given the cart is open with one mug in it", () ->
                new StoreCatalogPage(driver).open().openProduct(MUG.product(), MUG.title()).addToCart(1).viewCart());
    }

    private static CheckoutPages checkOut(CartPage cart) {
        return Allure.step("And standard delivery is chosen at checkout", () ->
                cart.checkout().chooseDelivery(PURCHASE.input().delivery()));
    }
}
