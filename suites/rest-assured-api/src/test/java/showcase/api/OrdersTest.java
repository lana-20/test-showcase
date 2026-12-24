package showcase.api;

import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.nullValue;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.DynamicTest.dynamicTest;
import static showcase.api.Answers.NO_DELIVERY;
import static showcase.api.Answers.invalid;
import static showcase.api.Answers.problem;
import static showcase.api.Data.CARD;
import static showcase.api.Data.with;

import io.restassured.http.ContentType;
import io.restassured.response.ValidatableResponse;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.Callable;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.stream.Stream;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestFactory;

/** Paying: declined and wrong cards, and an order that is sent twice. */
class OrdersTest {
    @TestFactory
    Stream<DynamicTest> declinedCards() {
        List<Map<String, String>> cases = Data.CASES.getList("declinedCards");
        return cases.stream().map(c -> dynamicTest("a card refused with \"%s\" places no order and keeps the cart".formatted(c.get("why")), () -> {
            StoreApi api = Customer.readyToPay();
            String key = StoreApi.newKey();
            Map<String, Object> before = api.cart().statusCode(200).extract().jsonPath().getMap("$");
            api.placeOrder(with(CARD, Map.of("number", c.get("number"))), key).spec(problem(402, c.get("why")));
            api.orders().statusCode(200).body("orders", empty());
            api.cart().statusCode(200).body("$", equalTo(before));
            api.placeOrder(CARD, key).statusCode(201); // the key wasn't spent
        }));
    }

    @TestFactory
    @SuppressWarnings("unchecked")
    Stream<DynamicTest> invalidCards() {
        List<Map<String, Object>> cases = Data.CASES.getList("invalidCards");
        return cases.stream().map(c -> dynamicTest("a card with %s is refused".formatted(c.get("what")), () -> {
            StoreApi api = Customer.readyToPay();
            api.placeOrder(with(CARD, (Map<String, Object>) c.get("change"))).spec(invalid((Map<String, Object>) c.get("errors")));
            api.orders().statusCode(200).body("orders", empty());
        }));
    }

    @Test
    @DisplayName("an order needs items, then delivery")
    void orderNeeds() {
        StoreApi api = Customer.create().api();
        api.placeOrder(CARD).spec(problem(409, "The cart is empty."));
        api.add("mug", 1).statusCode(201);
        api.placeOrder(CARD).spec(problem(409, NO_DELIVERY));
    }

    @Test
    @DisplayName("delivery chosen for a gift card doesn't cover a mug added later")
    void giftCardDelivery() {
        StoreApi api = Customer.create().api();
        api.add(Map.of("product", "giftcard", "variant", "25", "quantity", 1, "recipientEmail", "grace@example.com")).statusCode(201);
        api.deliver(null, Data.NAME_AND_EMAIL).statusCode(200);
        api.add("mug", 1).statusCode(201);
        api.cart().statusCode(200).body("delivery", nullValue()).body("amounts", nullValue());
        api.placeOrder(CARD).spec(problem(409, NO_DELIVERY));
    }

    @Test
    @DisplayName("an order sent again is placed once")
    void sentAgain() {
        StoreApi api = Customer.readyToPay();
        String key = StoreApi.newKey();
        Map<String, Object> first = api.placeOrder(CARD, key).statusCode(201).extract().jsonPath().getMap("$");
        api.placeOrder(CARD, key).statusCode(201).header("Idempotency-Replayed", "true").body("$", equalTo(first));
        api.orders().statusCode(200).body("orders", hasSize(1));
    }

    @Test
    @DisplayName("an order sent five times at once is placed once")
    void sentAtOnce() throws Exception {
        StoreApi api = Customer.readyToPay();
        String key = StoreApi.newKey();
        Callable<ValidatableResponse> send = () -> api.placeOrder(CARD, key);
        Set<String> ids = new HashSet<>();
        try (var pool = Executors.newFixedThreadPool(5)) {
            for (Future<ValidatableResponse> response : pool.invokeAll(List.of(send, send, send, send, send))) {
                ids.add(response.get().statusCode(201).extract().path("id"));
            }
        }
        assertEquals(1, ids.size());
        api.orders().statusCode(200).body("orders", hasSize(1));
    }

    @Test
    @DisplayName("a key can't be used for a different order")
    void keyReused() {
        StoreApi api = Customer.readyToPay();
        String key = StoreApi.newKey();
        api.placeOrder(CARD, key).statusCode(201);
        api.placeOrder(with(CARD, Map.of("name", "Grace Hopper")), key)
                .spec(problem(422, "That Idempotency-Key was used for a different order."));
    }

    @Test
    @DisplayName("an order needs an Idempotency-Key")
    void noKey() {
        Customer.readyToPay().request().contentType(ContentType.JSON).body(Map.of("card", CARD)).post("/orders").then()
                .spec(problem(400, "Send an Idempotency-Key header."));
    }

    @Test
    @DisplayName("WELCOME10 works for one order, and order numbers count up")
    void codeForOneOrder() {
        StoreApi api = Customer.create().api();
        for (var order : List.of(Map.entry("WELCOME10", "MS-000001"), Map.entry("SHIPFREE", "MS-000002"))) {
            api.add("mug", 1).statusCode(201);
            api.applyCode(order.getKey()).statusCode(200);
            api.deliver("standard", Data.ADDRESS).statusCode(200);
            api.placeOrder(CARD).statusCode(201).body("number", equalTo(order.getValue()));
        }
        api.add("mug", 1).statusCode(201);
        api.applyCode("WELCOME10").spec(invalid(Map.of("code", "That code has already been used.")));
        api.orders().statusCode(200).body("orders.number", equalTo(List.of("MS-000002", "MS-000001"))); // newest first
    }
}
