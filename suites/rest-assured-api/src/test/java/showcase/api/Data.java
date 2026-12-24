package showcase.api;

import io.restassured.path.json.JsonPath;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;

/** What the tests send and expect, from the files every suite shares. */
final class Data {
    private static final Path REPO = Path.of("../..").toAbsolutePath().normalize();

    /** The purchase every suite makes. */
    static final JsonPath PURCHASE = read("suites/common/purchase.json");
    /** The requests every API suite makes. */
    static final JsonPath CASES = read("suites/common/api-cases.json");
    /** Morpho Market's own pricing cases. */
    static final JsonPath PRICING = read("demo-app/shop/pricing-cases.json");

    static final Map<String, Object> ADDRESS = PURCHASE.getMap("input.address");
    static final Map<String, Object> CARD = PURCHASE.getMap("input.card");
    static final Map<String, Object> NAME_AND_EMAIL = Map.of("name", ADDRESS.get("name"), "email", ADDRESS.get("email"));

    private Data() {}

    private static JsonPath read(String file) {
        return new JsonPath(REPO.resolve(file).toFile());
    }

    /** A JSON object, written as JSON. */
    static Map<String, Object> json(String text) {
        return new JsonPath(text).getMap("$");
    }

    /** A copy of an object with some fields changed. */
    static Map<String, Object> with(Map<String, Object> object, Map<String, Object> changes) {
        Map<String, Object> copy = new HashMap<>(object);
        copy.putAll(changes);
        return copy;
    }
}
