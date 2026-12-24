package showcase.bidi.tests;

import io.qameta.allure.Allure;
import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import java.util.Map;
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
import showcase.bidi.support.StoreCases;

/**
 * What a shopper meets around the purchase. Every UI suite runs these tests:
 * their names, steps, inputs and expected texts come from suites/common/store-cases.json.
 */
@Epic("Morpho Market web store")
@Feature("Around the purchase")
@ExtendWith({BrowserSession.class, ConsoleGuardExtension.class}) // in this order: the guard checks before the session quits
class StoreTest {
    private static final Purchase PURCHASE = Purchase.load();
    private static final StoreCases STORE = StoreCases.load();
    private static final Map<String, String> ITEM = STORE.input().item();
    private static final Map<String, String> EXPECTED = STORE.expected();

    @Test
    void an_unknown_discount_code_says_it_is_not_valid(RemoteWebDriver driver) {
        begin("unknownCode");
        CartPage cart = Allure.step("Given a mug is in the cart", () -> addMug(new CatalogPage(driver).open()));
        Allure.step("When the code WELCOME99 is applied", () -> cart.applyCode(STORE.input().unknownCode()));
        Allure.step("Then the store says the code isn't valid", () -> cart.expectCodeMessage(EXPECTED.get("unknownCode")));
        Allure.step("And the total stays the same", () -> cart.expectTotal(EXPECTED.get("itemTotal")));
    }

    @Test
    void a_declined_card_says_so_and_keeps_the_cart(RemoteWebDriver driver) {
        begin("declinedCard");
        CartPage cart = Allure.step("Given a mug is in the cart", () -> addMug(new CatalogPage(driver).open()));
        ReviewPage review = Allure.step("And checkout is filled in with a card that is declined", () ->
                checkOut(cart, STORE.input().declinedCard()));
        Allure.step("When the order is placed", () -> {
            review.placeOrder();
        });
        Allure.step("Then the store says the card was declined", () -> review.expectPaymentError(EXPECTED.get("declined")));
        Allure.step("And the mug is still in the cart", () -> review.viewCart().expectQuantity(ITEM.get("product"), 1));
    }

    @Test
    void the_quantity_stops_at_10(RemoteWebDriver driver) {
        begin("quantityLimit");
        int most = STORE.input().maxQuantity();
        ProductPage product = Allure.step("Given the mug is open", () -> openMug(new CatalogPage(driver).open()));
        Allure.step("When its quantity is raised to 10", () -> product.raiseQuantity(most));
        Allure.step("Then it can't be raised further", product::expectNoMore);
        Allure.step("When 10 are added to the cart", product::add);
        CartPage cart = Allure.step("Then the cart shows 10 items", () -> {
            CartPage opened = product.viewCart();
            opened.expectCartCount(most);
            return opened;
        });
        Allure.step("And the cart can't raise it further", () -> cart.expectNoMore(ITEM.get("product")));
    }

    @Test
    void removing_the_last_item_empties_the_cart(RemoteWebDriver driver) {
        begin("lastItemRemoved");
        CartPage cart = Allure.step("Given a mug is in the cart", () -> addMug(new CatalogPage(driver).open()));
        Allure.step("When the mug is removed", () -> cart.removeLast(ITEM.get("product")));
        Allure.step("Then the cart says it is empty", () -> {
            cart.expectEmpty(EXPECTED.get("emptyCart"));
            cart.expectCartCount(0);
        });
    }

    @Test
    void a_one_time_code_is_refused_on_a_second_order(RemoteWebDriver driver) {
        begin("codeUsedOnce");
        ConfirmationPage confirmation = Allure.step("Given an order was placed with the code WELCOME10", () -> {
            CartPage first = addMug(new CatalogPage(driver).open());
            first.applyCode(STORE.input().onceCode());
            first.expectCodeMessage(PURCHASE.expected().codeMessage());
            ConfirmationPage placed = checkOut(first, PURCHASE.input().card()).placeOrder();
            placed.expectNumber(PURCHASE.expected().orderNumber());
            return placed;
        });
        CartPage cart = Allure.step("And another mug is in the cart", () -> addMug(confirmation.keepShopping()));
        Allure.step("When the code WELCOME10 is applied", () -> cart.applyCode(STORE.input().onceCode()));
        Allure.step("Then the store says the code was already used", () -> cart.expectCodeMessage(EXPECTED.get("usedCode")));
    }

    /** Names and tags the test as store-cases.json does. */
    private static void begin(String key) {
        Allure.getLifecycle().updateTestCase(result -> result.setName(STORE.name(key)));
        Allure.label("tag", STORE.tag());
    }

    private static ProductPage openMug(CatalogPage catalog) {
        return catalog.openProduct(ITEM.get("product"), ITEM.get("title"));
    }

    /** Adds one mug, from the catalog, and opens the cart. */
    private static CartPage addMug(CatalogPage catalog) {
        CartPage cart = openMug(catalog).addToCart(1).viewCart();
        cart.expectCartCount(1);
        return cart;
    }

    private static ReviewPage checkOut(CartPage cart, Map<String, String> card) {
        CheckoutPages checkout = cart.checkout().chooseDelivery(PURCHASE.input().delivery());
        checkout.enterAddress(PURCHASE.input().address());
        return checkout.payWith(card);
    }
}
