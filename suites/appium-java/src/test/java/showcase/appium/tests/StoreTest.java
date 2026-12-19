package showcase.appium.tests;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import showcase.appium.pages.CartScreen;
import showcase.appium.pages.CatalogScreen;
import showcase.appium.pages.CheckoutScreens;
import showcase.appium.support.BaseTest;

/** One store behavior per test, short enough that a failure names its cause. */
@Epic("Morpho Market on Android")
@Feature("Store")
class StoreTest extends BaseTest {

    private CartScreen cartWithAMug() {
        return new CatalogScreen(driver).launchFresh().openProduct("mug").addToCart(1).viewCart();
    }

    @ParameterizedTest
    @ValueSource(strings = {"tee", "hoodie"}) // the first row
    void catalog_lists_the_product(String product) {
        assertTrue(new CatalogScreen(driver).launchFresh().lists(product), product);
    }

    @Test
    void scrolling_reaches_a_product_below_the_fold() {
        new CatalogScreen(driver).launchFresh().openProduct("stickers").expectTitle("CHALLENGES Sticker Pack");
    }

    @Test
    void refused_code_says_why_and_takes_nothing_off() {
        CartScreen cart = cartWithAMug();
        cart.applyCode("EXPIRED20");
        cart.expectCodeMessage("That code has expired.");
        cart.expectNoDiscount();
    }

    @Test
    void removing_the_last_item_asks_first() {
        CartScreen cart = cartWithAMug();
        assertEquals("Remove Wait For It Mug?", cart.takeOneOff("mug"));
        cart.cancelRemoval();
        cart.expectQuantity("mug", 1);
        cart.takeOneOff("mug");
        cart.confirmRemoval();
        cart.expectEmpty();
    }

    @Test
    void address_form_says_what_is_missing() {
        CheckoutScreens checkout = cartWithAMug().checkout().chooseDelivery("standard");
        checkout.submitAddressWithOnlyZip("123");
        checkout.expectFieldError("name", "Enter your name.");
        checkout.expectFieldError("state", "Choose a state.");
        checkout.expectFieldError("zip", "Enter a 5-digit ZIP code.");
    }
}
