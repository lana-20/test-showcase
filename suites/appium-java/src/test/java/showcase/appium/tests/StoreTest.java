package showcase.appium.tests;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import io.qameta.allure.Allure;
import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import showcase.appium.pages.CartScreen;
import showcase.appium.pages.CatalogScreen;
import showcase.appium.pages.CheckoutScreens;
import showcase.appium.pages.ProductScreen;
import showcase.appium.support.BaseTest;
import showcase.appium.support.Purchase;
import showcase.appium.support.StoreScenario;

/**
 * One store behavior per test, short enough that a failure names its cause. The
 * shared tests' steps, inputs and expected texts come from suites/common/store.json.
 */
@Epic("Morpho Market on Android")
@Feature("Store")
class StoreTest extends BaseTest {
    private static final Purchase PURCHASE = Purchase.load();
    private static final String MUG = PURCHASE.input().items().get(1).product();

    @ParameterizedTest
    @ValueSource(strings = {"tee", "hoodie"}) // the first row
    void catalog_lists_the_product(String product) {
        assertTrue(new CatalogScreen(driver).launchFresh().lists(product), product);
    }

    @Test
    void a_product_below_the_fold_is_scrolled_to() {
        StoreScenario fold = scenario("belowTheFold");
        CatalogScreen catalog = Allure.step("Given the store is open with an empty cart", () ->
                new CatalogScreen(driver).launchFresh());
        ProductScreen product = Allure.step("When the CHALLENGES Sticker Pack is opened from below the fold", () ->
                catalog.openProduct(fold.input().get("product")));
        Allure.step("Then its page shows its name", () -> {
            product.expectTitle(fold.expected().get("title"));
        });
    }

    @Test
    void refused_code_says_why_and_takes_nothing_off() {
        StoreScenario refused = scenario("refusedCode");
        CartScreen cart = cartWithAMug();
        Allure.step("When the code EXPIRED20 is applied", () -> cart.applyCode(refused.input().get("code")));
        Allure.step("Then the store says the code has expired", () ->
                cart.expectCodeMessage(refused.expected().get("codeMessage")));
        Allure.step("And nothing is taken off", () -> cart.expectNoDiscount());
    }

    @Test
    void removing_the_last_item_asks_first() {
        StoreScenario removal = scenario("removeLastItem");
        CartScreen cart = cartWithAMug();
        String question = Allure.step("When the mug is taken off", () -> cart.takeOneOff(MUG));
        Allure.step("Then the store asks before removing it", () ->
                assertEquals(removal.expected().get("question"), question));
        Allure.step("When the question is canceled", () -> cart.cancelRemoval());
        Allure.step("Then the cart still has one mug", () -> cart.expectQuantity(MUG, 1));
        Allure.step("When the mug is taken off again and that is confirmed", () -> {
            cart.takeOneOff(MUG);
            cart.confirmRemoval();
        });
        Allure.step("Then the cart is empty", () -> cart.expectEmpty());
    }

    @Test
    void address_form_says_what_is_missing() {
        StoreScenario errors = scenario("addressErrors");
        CartScreen cart = cartWithAMug();
        CheckoutScreens checkout = Allure.step("And standard delivery is chosen at checkout", () ->
                cart.checkout().chooseDelivery(PURCHASE.input().delivery()));
        Allure.step("When the address is submitted with only the ZIP 123", () ->
                checkout.submitAddressWithOnlyZip(errors.input().get("zip")));
        Allure.step("Then the form says what is wrong with the name, the state and the ZIP", () -> {
            for (String field : List.of("name", "state", "zip")) {
                checkout.expectFieldError(field, errors.expected().get(field));
            }
        });
    }

    /** The shared test's inputs and expected texts. Names and tags this test as the shared one. */
    private static StoreScenario scenario(String key) {
        StoreScenario scenario = StoreScenario.load(key);
        Allure.getLifecycle().updateTest(result -> result.setName(scenario.test()));
        Allure.label("tag", scenario.tag());
        return scenario;
    }

    private CartScreen cartWithAMug() {
        return Allure.step("Given the cart is open with one mug in it", () ->
                new CatalogScreen(driver).launchFresh().openProduct(MUG).addToCart(1).viewCart());
    }
}
