package showcase.api;

import static io.qameta.allure.Allure.step;
import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.matchesPattern;
import static org.hamcrest.Matchers.nullValue;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static showcase.api.Data.PURCHASE;
import static showcase.api.Data.json;

import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import io.restassured.response.ValidatableResponse;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/**
 * The purchase every suite makes, through the API: the same items, code, address
 * and card from suites/common/purchase.json, and the same receipt to the cent.
 */
@Epic("Morpho Market API")
@Feature("Purchase")
class PurchaseTest {
    private static final List<Map<String, Object>> ITEMS = List.of(
            json("""
                 {"key": "tee_M", "product": "tee", "variant": "M", "name": "Logo Tee (M)", "quantity": 2, "unitPrice": 2400, "recipientEmail": null}"""),
            json("""
                 {"key": "mug", "product": "mug", "variant": null, "name": "Wait For It Mug", "quantity": 1, "unitPrice": 1600, "recipientEmail": null}"""));

    /** "-$6.40" on the page is 640 in the API: cents, and a discount has no sign. */
    private static Map<String, Object> amounts() {
        Map<String, Object> amounts = new HashMap<>(Map.of("currency", "USD", "giftCards", 0));
        PURCHASE.<String, String>getMap("expected.summary").forEach((line, text) -> amounts.put(line, Integer.valueOf(text.replaceAll("\\D", ""))));
        return amounts;
    }

    @Test
    @DisplayName("two tees and a mug are bought with a discount code")
    void purchase() {
        StoreApi api = Customer.create().api();
        String code = PURCHASE.getString("input.code");
        String delivery = PURCHASE.getString("input.delivery");

        step("Given a signed-in customer has an empty cart", () -> {
            api.cart().statusCode(200).body("$", equalTo(json("""
                {"items": [], "itemCount": 0, "code": null, "codeMessage": null, "delivery": null, "weightGrams": 0, "amounts": null}""")));
        });
        step("When 2 Logo Tees in size M are added to the cart", () -> {
            api.add(PURCHASE.getString("input.items[0].product"), PURCHASE.getString("input.items[0].size"), PURCHASE.getInt("input.items[0].quantity"))
                    .statusCode(201);
        });
        step("And 1 Wait For It Mug is added to the cart", () -> {
            api.add(PURCHASE.getString("input.items[1].product"), PURCHASE.getInt("input.items[1].quantity")).statusCode(201);
        });
        step("Then the cart shows 3 items", () -> {
            api.cart().statusCode(200).body("items", equalTo(ITEMS)).body("itemCount", equalTo(PURCHASE.getInt("expected.cartCount")));
        });
        step("When the code WELCOME10 is applied", () -> {
            api.applyCode(code).statusCode(200).body("code", equalTo(code))
                    .body("codeMessage", equalTo(PURCHASE.getString("expected.codeMessage")));
        });
        ValidatableResponse summary = step("And standard delivery to the address is chosen",
                () -> api.deliver(delivery, Data.ADDRESS).statusCode(200));
        step("Then every line of the order summary is right", () -> {
            summary.body("amounts", equalTo(amounts()));
        });
        ValidatableResponse placed = step("When the order is placed with the approved test card",
                () -> api.placeOrder(Data.CARD).statusCode(201));
        Map<String, Object> order = placed.extract().jsonPath().getMap("$");
        String id = (String) order.get("id");
        step("Then the order is confirmed and the cart is empty", () -> {
            placed.header("Location", "/api/orders/" + id)
                    .body("id", matchesPattern("[0-9a-f-]{36}"))
                    .body("placedAt", matchesPattern("\\d{4}-\\d\\d-\\d\\dT[\\d:.]+Z"));
            // The whole order, so a field that shouldn't be there, such as the card, fails here.
            assertEquals(Map.of("id", id, "placedAt", order.get("placedAt"), "number", PURCHASE.getString("expected.orderNumber"),
                    "items", ITEMS, "code", code, "delivery", Map.of("method", delivery, "address", Data.ADDRESS), "amounts", amounts()), order);
            api.cart().statusCode(200).body("items", empty()).body("itemCount", equalTo(0))
                    .body("code", nullValue()).body("amounts", nullValue());
        });
        step("And the order is listed in Orders", () -> {
            api.orders().statusCode(200).body("$", equalTo(Map.of("orders", List.of(order))));
            api.order(id).statusCode(200).body("$", equalTo(order));
        });
    }
}
