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
import showcase.appium.support.StoreCases;

/**
 * What a shopper meets around the purchase. Every UI suite runs these tests:
 * their names, steps, inputs and expected texts come from suites/common/store-cases.json.
 */
@Epic("Morpho Market on Android")
@Feature("Around the purchase")
class StoreTest extends BaseTest {
    private static final Purchase PURCHASE = Purchase.load();
    private static final StoreCases STORE = StoreCases.load();
    private static final Map<String, String> ITEM = STORE.input().item();
    private static final Map<String, String> EXPECTED = STORE.expected();

    @Test
    void an_unknown_discount_code_says_it_is_not_valid() {
        begin("unknownCode");
        CartScreen cart = Allure.step("Given a mug is in the cart", () -> addMug(new CatalogScreen(driver).launchFresh()));
        Allure.step("When the code WELCOME99 is applied", () -> cart.applyCode(STORE.input().unknownCode()));
        Allure.step("Then the store says the code isn't valid", () -> cart.expectCodeMessage(EXPECTED.get("unknownCode")));
        Allure.step("And the total stays the same", () -> cart.expectTotal(EXPECTED.get("itemTotal")));
    }

    @Test
    void a_declined_card_says_so_and_keeps_the_cart() {
        begin("declinedCard");
        CartScreen cart = Allure.step("Given a mug is in the cart", () -> addMug(new CatalogScreen(driver).launchFresh()));
        ReviewScreen review = Allure.step("And checkout is filled in with a card that is declined", () ->
                checkOut(cart, STORE.input().declinedCard()));
        Allure.step("When the order is placed", () -> {
            review.placeOrder();
        });
        Allure.step("Then the store says the card was declined", () -> review.expectPaymentError(EXPECTED.get("declined")));
        Allure.step("And the mug is still in the cart", () -> review.viewCart().expectQuantity(ITEM.get("product"), 1));
    }

    @Test
    void the_quantity_stops_at_10() {
        begin("quantityLimit");
        int most = STORE.input().maxQuantity();
        ProductScreen product = Allure.step("Given the mug is open", () -> openMug(new CatalogScreen(driver).launchFresh()));
        Allure.step("When its quantity is raised to 10", () -> product.raiseQuantity(most));
        Allure.step("Then it can't be raised further", product::expectNoMore);
        Allure.step("When 10 are added to the cart", product::add);
        CartScreen cart = Allure.step("Then the cart shows 10 items", () -> {
            CartScreen opened = product.viewCart();
            opened.expectCartCount(most);
            return opened;
        });
        Allure.step("And the cart can't raise it further", () -> cart.expectNoMore(ITEM.get("product")));
    }

    @Test
    void removing_the_last_item_empties_the_cart() {
        begin("lastItemRemoved");
        CartScreen cart = Allure.step("Given a mug is in the cart", () -> addMug(new CatalogScreen(driver).launchFresh()));
        Allure.step("When the mug is removed", () -> cart.removeLast(ITEM.get("product")));
        Allure.step("Then the cart says it is empty", () -> {
            cart.expectEmpty(EXPECTED.get("emptyCart"));
            cart.expectCartCount(0);
        });
    }

    @Test
    void a_one_time_code_is_refused_on_a_second_order() {
        begin("codeUsedOnce");
        ConfirmationScreen confirmation = Allure.step("Given an order was placed with the code WELCOME10", () -> {
            CartScreen first = addMug(new CatalogScreen(driver).launchFresh());
            first.applyCode(STORE.input().onceCode());
            first.expectCodeMessage(PURCHASE.expected().codeMessage());
            ConfirmationScreen placed = checkOut(first, PURCHASE.input().card()).placeOrder();
            placed.expectNumber(PURCHASE.expected().orderNumber());
            return placed;
        });
        CartScreen cart = Allure.step("And another mug is in the cart", () -> addMug(confirmation.keepShopping()));
        Allure.step("When the code WELCOME10 is applied", () -> cart.applyCode(STORE.input().onceCode()));
        Allure.step("Then the store says the code was already used", () -> cart.expectCodeMessage(EXPECTED.get("usedCode")));
    }

    /** Names and tags the test as store-cases.json does. */
    private static void begin(String key) {
        Allure.getLifecycle().updateTest(result -> result.setName(STORE.name(key)));
        Allure.label("tag", STORE.tag());
    }

    private static ProductScreen openMug(CatalogScreen catalog) {
        return catalog.openProduct(ITEM.get("product")).expectTitle(ITEM.get("title"));
    }

    /** Adds one mug, from the catalog, and opens the cart. */
    private static CartScreen addMug(CatalogScreen catalog) {
        CartScreen cart = openMug(catalog).addToCart(1).viewCart();
        cart.expectCartCount(1);
        return cart;
    }

    private static ReviewScreen checkOut(CartScreen cart, Map<String, String> card) {
        CheckoutScreens checkout = cart.checkout().chooseDelivery(PURCHASE.input().delivery());
        checkout.enterAddress(PURCHASE.input().address());
        return checkout.payWith(card);
    }
}
