package showcase.bidi.support;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;
import org.openqa.selenium.json.Json;

/**
 * One of the five shorter tests every web suite runs: its tag, inputs and
 * expected texts, from suites/common/store.json.
 */
public record StoreScenario(String tag, Map<String, String> input, Map<String, String> expected) {
    private static final Path FILE = Path.of("../common/store.json");

    @SuppressWarnings("unchecked")
    public static StoreScenario load(String key) {
        try {
            Map<String, Object> json = new Json().toType(Files.readString(FILE), Json.MAP_TYPE);
            var scenario = ((Map<String, Map<String, Object>>) json.get("tests")).get(key);
            return new StoreScenario((String) scenario.get("tag"),
                    (Map<String, String>) scenario.getOrDefault("input", Map.of()),
                    (Map<String, String>) scenario.getOrDefault("expected", Map.of()));
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }
}
