package showcase.api;

import static io.restassured.RestAssured.given;
import static io.restassured.config.LogConfig.logConfig;
import static io.restassured.config.RestAssuredConfig.config;

import io.restassured.builder.RequestSpecBuilder;
import io.restassured.http.ContentType;
import io.restassured.response.ValidatableResponse;
import io.restassured.specification.RequestSpecification;
import java.util.HashMap;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;

/**
 * The store API as its tests use it: one method per endpoint. The methods send
 * and return; the tests decide what the answer should have been. A failed check
 * prints the request and the response, without the session token.
 */
record StoreApi(String token) {
    // ci/run-rest-assured-api.sh starts the store and sets DEMO_URL.
    private static final String DEMO_URL = Objects.requireNonNull(System.getenv("DEMO_URL"), "set DEMO_URL, or use ci/run-rest-assured-api.sh");
    private static final RequestSpecification STORE = new RequestSpecBuilder()
            .setBaseUri(DEMO_URL.replaceAll("/+$", "") + "/api")
            .setConfig(config().logConfig(logConfig().enableLoggingOfRequestAndResponseIfValidationFails().blacklistHeader("Authorization")))
            .build();

    /** The API with nobody signed in. */
    static final StoreApi GUEST = new StoreApi(null);

    /** A request as this customer, for what the methods below don't cover. */
    RequestSpecification request() {
        RequestSpecification request = given().spec(STORE);
        return token == null ? request : request.header("Authorization", "Bearer " + token);
    }

    private RequestSpecification sending(Object body) {
        return request().contentType(ContentType.JSON).body(body);
    }

    ValidatableResponse send(String method, String path) { return request().request(method, "/" + path).then(); }

    ValidatableResponse products() { return send("GET", "products"); }
    ValidatableResponse product(String id) { return send("GET", "products/" + id); }
    ValidatableResponse register(String email, String password) {
        return sending(Map.of("email", email, "password", password)).post("/customers").then();
    }
    ValidatableResponse signIn(String email, String password) {
        return sending(Map.of("email", email, "password", password)).post("/sessions").then();
    }
    ValidatableResponse signIn(String email, String password, int ttlSeconds) {
        return sending(Map.of("email", email, "password", password, "ttlSeconds", ttlSeconds)).post("/sessions").then();
    }
    ValidatableResponse signOut() { return send("DELETE", "sessions/current"); }

    ValidatableResponse cart() { return send("GET", "cart"); }
    ValidatableResponse add(Map<String, Object> item) { return sending(item).post("/cart/items").then(); }
    ValidatableResponse add(String product, int quantity) { return add(Map.of("product", product, "quantity", quantity)); }
    ValidatableResponse add(String product, String variant, int quantity) {
        return add(Map.of("product", product, "variant", variant, "quantity", quantity));
    }
    ValidatableResponse setQuantity(String key, int quantity) {
        return sending(Map.of("quantity", quantity)).patch("/cart/items/{key}", key).then();
    }
    ValidatableResponse remove(String key) { return send("DELETE", "cart/items/" + key); }
    ValidatableResponse applyCode(String code) { return sending(Map.of("code", code)).post("/cart/code").then(); }
    ValidatableResponse removeCode() { return send("DELETE", "cart/code"); }
    ValidatableResponse deliver(String method, Map<String, Object> address) {
        Map<String, Object> delivery = new HashMap<>(Map.of("address", address));
        if (method != null) delivery.put("method", method);
        return sending(delivery).put("/cart/delivery").then();
    }

    ValidatableResponse placeOrder(Map<String, Object> card) { return placeOrder(card, newKey()); }
    ValidatableResponse placeOrder(Map<String, Object> card, String key) {
        return sending(Map.of("card", card)).header("Idempotency-Key", key).post("/orders").then();
    }
    ValidatableResponse orders() { return send("GET", "orders"); }
    ValidatableResponse order(String id) { return send("GET", "orders/" + id); }

    static String newKey() { return UUID.randomUUID().toString(); }
}
