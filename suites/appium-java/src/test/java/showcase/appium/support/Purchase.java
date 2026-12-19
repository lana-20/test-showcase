package showcase.appium.support;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Map;
import org.openqa.selenium.json.Json;

/**
 * The purchase every suite makes: its steps, inputs and expected texts,
 * from suites/common/purchase.json. Gradle runs the tests in the
 * suite's own directory, so the file is one level up.
 */
public record Purchase(String test, String tag, Input input, Expected expected) {
    public record Item(String product, String title, String size, int quantity) {}

    public record Input(List<Item> items, String code, String delivery, Map<String, String> address,
                        Map<String, String> card) {}

    public record Expected(int cartCount, String codeMessage, Map<String, String> summary, String orderNumber,
                           String total) {}

    private static final Path FILE = Path.of("../common/purchase.json");

    public static Purchase load() {
        try {
            Map<String, Object> json = new Json().toType(Files.readString(FILE), Json.MAP_TYPE);
            Map<String, Object> in = map(json.get("input"));
            Map<String, Object> out = map(json.get("expected"));
            return new Purchase((String) json.get("test"), (String) json.get("tag"),
                    new Input(((List<?>) in.get("items")).stream().map(Purchase::item).toList(),
                            (String) in.get("code"), (String) in.get("delivery"), map(in.get("address")), map(in.get("card"))),
                    new Expected(((Number) out.get("cartCount")).intValue(), (String) out.get("codeMessage"),
                            map(out.get("summary")), (String) out.get("orderNumber"), (String) out.get("total")));
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private static Item item(Object json) {
        Map<String, Object> item = map(json);
        return new Item((String) item.get("product"), (String) item.get("title"), (String) item.get("size"),
                ((Number) item.get("quantity")).intValue());
    }

    @SuppressWarnings("unchecked")
    private static <T> Map<String, T> map(Object json) {
        return (Map<String, T>) json;
    }
}
