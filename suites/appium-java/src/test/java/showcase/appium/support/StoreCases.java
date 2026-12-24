package showcase.appium.support;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import org.openqa.selenium.json.Json;

/**
 * The five tests around the purchase: their names, inputs and expected texts,
 * from suites/common/store-cases.json.
 */
public record StoreCases(String tag, Input input, Map<String, String> expected, Map<String, Map<String, Object>> tests) {
    public record Input(Map<String, String> item, String unknownCode, String onceCode, Map<String, String> declinedCard,
                        int maxQuantity) {}

    private static final Path FILE = Path.of("../common/store-cases.json");

    /** The name of a test, by its key in the file. */
    public String name(String key) {
        return (String) tests.get(key).get("test");
    }

    public static StoreCases load() {
        try {
            Map<String, Object> json = new Json().toType(Files.readString(FILE), Json.MAP_TYPE);
            Map<String, Object> in = map(json.get("input"));
            return new StoreCases((String) json.get("tag"),
                    new Input(map(in.get("item")), (String) in.get("unknownCode"), (String) in.get("onceCode"),
                            map(in.get("declinedCard")), ((Number) in.get("maxQuantity")).intValue()),
                    map(json.get("expected")), map(json.get("tests")));
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    @SuppressWarnings("unchecked")
    private static <T> Map<String, T> map(Object json) {
        return (Map<String, T>) json;
    }
}
