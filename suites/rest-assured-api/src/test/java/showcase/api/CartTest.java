package showcase.api;

import static org.hamcrest.Matchers.empty;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.hasItem;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.nullValue;
import static org.junit.jupiter.api.DynamicTest.dynamicTest;
import static showcase.api.Answers.invalid;
import static showcase.api.Answers.problem;
import static showcase.api.Data.ADDRESS;
import static showcase.api.Data.json;
import static showcase.api.Data.with;
import static showcase.api.StoreApi.GUEST;

import java.util.List;
import java.util.Map;
import java.util.stream.Stream;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestFactory;

/** The catalog and the cart: what they show, and what the cart refuses. */
class CartTest {
    @Test
    @DisplayName("a product shows its price, its stock and its variants")
    void product() {
        Map<String, Object> tee = json("""
            {"id": "tee", "name": "Logo Tee", "category": "apparel", "description": "The morpho on soft cotton. XXL is $2.00 more.",
             "price": 2400, "inStock": true, "variants": [
               {"id": "XS", "label": "XS", "price": 2400, "inStock": true}, {"id": "S", "label": "S", "price": 2400, "inStock": true},
               {"id": "M", "label": "M", "price": 2400, "inStock": true}, {"id": "L", "label": "L", "price": 2400, "inStock": true},
               {"id": "XL", "label": "XL", "price": 2400, "inStock": true}, {"id": "XXL", "label": "XXL", "price": 2600, "inStock": true}]}""");
        GUEST.product("tee").statusCode(200).body("$", equalTo(tee));
        GUEST.products().statusCode(200).body("products", hasSize(13)).body("products", hasItem(tee));
        GUEST.product("sock-puppet").spec(problem(404, "There is no such product."));
    }

    @TestFactory
    @SuppressWarnings("unchecked")
    Stream<DynamicTest> refusedItems() {
        List<Map<String, Object>> cases = Data.CASES.getList("refusedItems");
        return cases.stream().map(c -> dynamicTest("the cart refuses " + c.get("what"), () -> {
            StoreApi api = Customer.create().api();
            api.add((Map<String, Object>) c.get("item")).spec(invalid((Map<String, Object>) c.get("errors")));
            api.cart().statusCode(200).body("items", empty());
        }));
    }

    @Test
    @DisplayName("the cart refuses what is out of stock")
    void outOfStock() {
        StoreApi api = Customer.create().api();
        api.add("beanie", 1).spec(problem(409, "That item is out of stock."));
        api.add("hoodie", "XL", 1).spec(problem(409, "That item is out of stock."));
        api.add("hoodie", "L", 1).statusCode(201);
    }

    @Test
    @DisplayName("the cart holds at most 10 of an item, however they are added")
    void tenAtMost() {
        StoreApi api = Customer.create().api();
        api.add("mug", 6).statusCode(201);
        api.add("mug", 5).spec(problem(409, "The cart holds at most 10 of an item."));
        api.add("mug", 4).statusCode(201).body("items.key", equalTo(List.of("mug"))).body("items.quantity", equalTo(List.of(10)))
                .body("itemCount", equalTo(10));
    }

    @Test
    @DisplayName("a quantity can be changed and an item removed")
    void changeAndRemove() {
        StoreApi api = Customer.create().api();
        api.add("mug", 3).statusCode(201);
        api.add("tee", "M", 2).statusCode(201);
        api.setQuantity("mug", 1).statusCode(200).body("itemCount", equalTo(3));
        api.setQuantity("mug", 0).spec(invalid(Map.of("quantity", "Enter a whole number from 1 to 10.")));
        api.remove("mug").statusCode(200).body("items.key", equalTo(List.of("tee_M"))).body("items.quantity", equalTo(List.of(2)))
                .body("itemCount", equalTo(2));
        api.remove("mug").spec(problem(404, "That item isn't in the cart."));
        api.setQuantity("mug", 1).spec(problem(404, "That item isn't in the cart."));
    }

    @Test
    @DisplayName("a code applies once")
    void codeOnce() {
        StoreApi api = Customer.create().api();
        api.add("tee", "M", 2).statusCode(201);
        api.applyCode("WELCOME10").statusCode(200);
        api.applyCode("WELCOME10").spec(invalid(Map.of("code", "WELCOME10 is already applied.")));
        api.applyCode("SHIPFREE").spec(invalid(Map.of("code", "Remove WELCOME10 to use another code.")));
        api.deliver("pickup", ADDRESS).statusCode(200).body("amounts.discount", equalTo(480));
        api.removeCode().statusCode(200).body("code", nullValue()).body("amounts.discount", equalTo(0));
    }

    @Test
    @DisplayName("each refused code says why")
    void refusedCodes() {
        StoreApi api = Customer.create().api();
        api.applyCode("WELCOME10").spec(problem(409, "The cart is empty."));
        api.add("mug", 1).statusCode(201);
        api.applyCode(" ").spec(invalid(Map.of("code", "Enter a code.")));
        api.applyCode("NOPE").spec(invalid(Map.of("code", "That code isn't valid.")));
        api.applyCode("EXPIRED20").spec(invalid(Map.of("code", "That code has expired.")));
    }

    @Test
    @DisplayName("a code comes off when the cart stops qualifying")
    void codeComesOff() {
        StoreApi api = Customer.create().api();
        api.add("mug", 2).statusCode(201);
        api.applyCode("MOBIUM5").statusCode(200);
        api.setQuantity("mug", 1).statusCode(200).body("code", nullValue()).body("codeMessage", equalTo("Add $14.00 more to use this code."));
    }

    @Test
    @DisplayName("delivery needs a method and a whole address")
    void delivery() {
        StoreApi api = Customer.create().api();
        api.deliver("standard", ADDRESS).spec(problem(409, "The cart is empty."));
        api.add("mug", 1).statusCode(201);
        api.deliver("drone", ADDRESS).spec(invalid(Map.of("method", "Choose one of: standard, express, pickup.")));
        api.deliver("standard", Map.of()).spec(invalid(Map.of(
                "name", "Enter your name.", "street", "Enter a street address.", "city", "Enter a city.", "state", "Choose a state.",
                "zip", "Enter a 5-digit ZIP code.", "email", "Enter a valid email address.")));
        for (String state : List.of("ZZ", "toString")) { // the second is a name every JavaScript object has
            api.deliver("standard", with(ADDRESS, Map.of("state", state))).spec(invalid(Map.of("state", "Choose a state.")));
        }
        api.deliver("pickup", Data.NAME_AND_EMAIL).statusCode(200);
    }
}
