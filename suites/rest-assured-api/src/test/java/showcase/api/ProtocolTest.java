package showcase.api;

import static showcase.api.Answers.problem;
import static showcase.api.StoreApi.GUEST;

import io.restassured.http.ContentType;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

/** Requests that are wrong before the store's rules come into it. */
class ProtocolTest {
    @Test
    @DisplayName("a body that isn't a JSON object is refused")
    void notAnObject() {
        StoreApi api = Customer.create().api();
        api.request().contentType(ContentType.JSON).body("{oops").post("/cart/items").then().spec(problem(400, "The body isn't valid JSON."));
        api.request().contentType(ContentType.JSON).body("[1]").post("/cart/items").then().spec(problem(400, "The body must be a JSON object."));
    }

    @Test
    @DisplayName("a body that isn't sent as JSON is refused")
    void notJson() {
        Customer.create().api().request().contentType(ContentType.TEXT).body("{\"product\":\"mug\",\"quantity\":1}")
                .post("/cart/items").then().spec(problem(415, "Send the body as application/json."));
    }

    @Test
    @DisplayName("a body over 64 KB is refused")
    void tooLarge() {
        Customer.create().api().add("x".repeat(70_000), 1).spec(problem(413, "Send at most 65536 bytes."));
    }

    @Test
    @DisplayName("a wrong method is told the right ones")
    void wrongMethod() {
        GUEST.send("DELETE", "products").spec(problem(405, "Use GET.")).header("Allow", "GET");
    }

    @Test
    @DisplayName("an unknown address is not found")
    void unknownAddress() {
        GUEST.send("GET", "coupons").spec(problem(404, "There is nothing at this address."));
    }

    @Test
    @DisplayName("an answer is never cached")
    void notCached() {
        Customer.create().api().cart().statusCode(200).header("Cache-Control", "no-store");
    }
}
