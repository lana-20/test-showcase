package showcase.api;

import static org.hamcrest.Matchers.equalTo;

import io.restassured.builder.ResponseSpecBuilder;
import io.restassured.specification.ResponseSpecification;
import java.util.HashMap;
import java.util.Map;

/** The error answers the tests expect. */
final class Answers {
    static final String NO_DELIVERY = "Choose a delivery method and address first.";
    static final String BAD_TOKEN = "The session token is unknown or has expired.";
    private static final Map<Integer, String> TITLES = Map.of(
            400, "Bad request", 401, "Not signed in", 402, "Payment declined", 404, "Not found", 405, "Method not allowed",
            409, "Conflict", 413, "Body too large", 415, "Unsupported media type", 422, "Invalid data");

    private Answers() {}

    /** The whole error answer: its status, its media type and exactly these fields. */
    static ResponseSpecification problem(int status, String detail) { return problem(status, detail, Map.of()); }

    /** Data the store refuses, with what is wrong with each field. */
    static ResponseSpecification invalid(Map<String, ?> errors) { return problem(422, "Some fields are missing or wrong.", errors); }

    private static ResponseSpecification problem(int status, String detail, Map<String, ?> errors) {
        Map<String, Object> body = new HashMap<>(Map.of("type", "about:blank", "title", TITLES.get(status), "status", status, "detail", detail));
        if (!errors.isEmpty()) body.put("errors", errors);
        return new ResponseSpecBuilder().expectStatusCode(status)
                .expectHeader("Content-Type", "application/problem+json; charset=utf-8").expectBody("$", equalTo(body)).build();
    }
}
