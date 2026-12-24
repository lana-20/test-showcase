package showcase.api;

import static org.hamcrest.Matchers.equalTo;
import static org.junit.jupiter.api.Assertions.assertAll;
import static org.junit.jupiter.api.DynamicTest.dynamicTest;
import static showcase.api.Data.with;

import io.restassured.response.ValidatableResponse;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.TestFactory;

/**
 * Morpho Market's own pricing cases (demo-app/shop/pricing-cases.json), priced by
 * the API. The file's other cases say what each planted bug does to a price; the
 * store's unit tests run those.
 */
class PricingTest {
    private static final Map<String, String> FIELDS = Map.of("merch", "amounts.merchandise", "gift", "amounts.giftCards", "grams", "weightGrams");

    @TestFactory
    Stream<DynamicTest> pricingCases() {
        List<Map<String, Object>> cases = Data.PRICING.getList("$");
        return cases.stream().filter(c -> !c.containsKey("bugs") && !c.containsKey("times"))
                .map(c -> dynamicTest("price " + c.get("name"), () -> price(c)));
    }

    @SuppressWarnings("unchecked")
    private static void price(Map<String, Object> c) {
        StoreApi api = Customer.create().api();
        for (Map<String, Object> line : (List<Map<String, Object>>) c.get("cart")) {
            api.add(item(api, line)).statusCode(201);
        }
        Map<String, Object> expected = (Map<String, Object>) c.get("expect");
        if (c.containsKey("coupon")) {
            ValidatableResponse applied = api.applyCode((String) c.get("coupon"));
            if (expected.containsKey("coupon_error")) {
                applied.spec(Answers.invalid(Map.of("code", expected.get("coupon_error"))));
                return;
            }
            applied.statusCode(200);
        }
        ValidatableResponse cart = api.deliver((String) c.get("method"), with(Data.ADDRESS, Map.of("state", c.getOrDefault("state", "CA"))))
                .statusCode(200);
        assertAll(expected.entrySet().stream()
                .map(e -> () -> cart.body(FIELDS.getOrDefault(e.getKey(), "amounts." + e.getKey()), equalTo(e.getValue()))));
    }

    private static Map<String, Object> item(StoreApi api, Map<String, Object> line) {
        String id = (String) line.get("id");
        Map<String, Object> item = new HashMap<>(Map.of("product", id, "quantity", line.get("qty")));
        if (line.containsKey("variant")) {
            // The cases name a phone case by its label; the API takes its id.
            List<Map<String, Object>> variants = api.product(id).statusCode(200).extract().path("variants");
            item.put("variant", variants.stream().filter(v -> v.containsValue(line.get("variant"))).findFirst().orElseThrow().get("id"));
        }
        if (id.equals("giftcard")) item.put("recipientEmail", "grace@example.com");
        return item;
    }
}
