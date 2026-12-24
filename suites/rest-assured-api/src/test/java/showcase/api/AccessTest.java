package showcase.api;

import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.equalTo;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.DynamicTest.dynamicTest;
import static showcase.api.Answers.BAD_TOKEN;
import static showcase.api.Answers.invalid;
import static showcase.api.Answers.problem;
import static showcase.api.StoreApi.GUEST;

import io.restassured.path.json.JsonPath;
import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Stream;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestFactory;

/** Who may do what: accounts, sessions, and one customer's data kept from another. */
class AccessTest {
    @TestFactory
    Stream<DynamicTest> needsASession() {
        List<List<String>> endpoints = Data.CASES.getList("protected");
        return endpoints.stream().map(e -> dynamicTest("%s /%s needs a session".formatted(e.get(0), e.get(1)), () -> {
            GUEST.send(e.get(0), e.get(1)).spec(problem(401, "Send a session token: Authorization: Bearer <token>."))
                    .header("WWW-Authenticate", "Bearer realm=\"morpho-market\"");
            new StoreApi("made-up-token").send(e.get(0), e.get(1)).spec(problem(401, BAD_TOKEN));
        }));
    }

    @Test
    @DisplayName("the catalog needs no session")
    void catalogIsPublic() {
        GUEST.products().statusCode(200);
    }

    @Test
    @DisplayName("a session ends when it expires")
    void sessionExpires() throws InterruptedException {
        Customer customer = Customer.create();
        JsonPath session = GUEST.signIn(customer.email(), customer.password(), 1).statusCode(201).extract().jsonPath();
        StoreApi shortLived = new StoreApi(session.getString("token"));
        shortLived.cart().statusCode(200);
        Instant deadline = Instant.now().plus(Duration.ofSeconds(5));
        while (shortLived.cart().extract().statusCode() == 200 && Instant.now().isBefore(deadline)) {
            Thread.sleep(100); // an explicit wait: it ends as soon as the session does
        }
        assertFalse(Instant.now().isBefore(Instant.parse(session.getString("expiresAt"))), "the session ended early");
        shortLived.cart().spec(problem(401, BAD_TOKEN));
        customer.api().cart().statusCode(200); // the longer session is untouched
    }

    @Test
    @DisplayName("a session ends at sign-out")
    void signOut() {
        StoreApi api = Customer.create().api();
        api.signOut().statusCode(204);
        api.cart().spec(problem(401, BAD_TOKEN));
    }

    @Test
    @DisplayName("a wrong password and an unknown email get the same answer")
    void wrongSignIn() {
        Customer customer = Customer.create();
        GUEST.signIn(customer.email(), "not the password").spec(problem(401, "The email or the password is wrong."));
        GUEST.signIn("nobody@example.com", customer.password()).spec(problem(401, "The email or the password is wrong."));
    }

    @Test
    @DisplayName("an account answers with no password in it")
    void account() {
        String email = "Ada." + UUID.randomUUID() + "@Example.com";
        Map<String, Object> account = GUEST.register(email, "correct horse battery").statusCode(201).extract().jsonPath().getMap("$");
        assertEquals(Map.of("id", account.get("id"), "email", email.toLowerCase()), account);
    }

    @Test
    @DisplayName("an email can have one account")
    void oneAccount() {
        GUEST.register(Customer.create().email().toUpperCase(), "another password").spec(problem(409, "That email already has an account."));
    }

    @Test
    @DisplayName("an account needs a valid email and a long enough password")
    void invalidAccount() {
        GUEST.register("ada", "short").spec(invalid(Map.of("email", "Enter a valid email address.", "password", "Use at least 8 characters.")));
    }

    @Test
    @DisplayName("a customer can't see another's cart or orders")
    void otherCustomer() {
        StoreApi api = Customer.readyToPay();
        String id = api.placeOrder(Data.CARD).statusCode(201).extract().path("id");
        api.add("pins", 1).statusCode(201);
        StoreApi other = Customer.create().api();
        // The same answer as an order that doesn't exist: it gives nothing away.
        other.order(id).spec(problem(404, "There is no such order."));
        other.order("no-such-order").spec(problem(404, "There is no such order."));
        other.orders().statusCode(200).body("$", equalTo(Map.of("orders", List.of())));
        other.cart().statusCode(200).body("items", empty());
    }
}
