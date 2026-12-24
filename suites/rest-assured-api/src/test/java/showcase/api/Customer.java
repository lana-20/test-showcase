package showcase.api;

import java.util.UUID;

/** A customer made for one test, so no test depends on another. */
record Customer(String email, String password, StoreApi api) {

    /** Registers and signs in a new customer, whose cart is empty. */
    static Customer create() {
        String email = UUID.randomUUID() + "@example.com";
        String password = "correct horse battery";
        StoreApi.GUEST.register(email, password).statusCode(201);
        String token = StoreApi.GUEST.signIn(email, password).statusCode(201).extract().path("token");
        return new Customer(email, password, new StoreApi(token));
    }

    /** A new customer with one mug in the cart and delivery chosen. */
    static StoreApi readyToPay() {
        StoreApi api = create().api();
        api.add("mug", 1).statusCode(201);
        api.deliver("standard", Data.ADDRESS).statusCode(200);
        return api;
    }
}
