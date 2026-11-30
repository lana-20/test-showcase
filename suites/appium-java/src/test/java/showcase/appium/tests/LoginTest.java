package showcase.appium.tests;

import static org.junit.jupiter.api.Assertions.assertEquals;

import io.qameta.allure.Epic;
import io.qameta.allure.Feature;
import org.junit.jupiter.api.Test;
import showcase.appium.pages.LoginScreen;
import showcase.appium.support.BaseTest;

@Epic("MobiumApp on Android")
@Feature("Login")
class LoginTest extends BaseTest {

    @Test
    void wrong_password_is_refused() {
        LoginScreen login = new LoginScreen(driver).open();
        login.signIn(LoginScreen.USER, "wrongpass");
        assertEquals("Incorrect username or password.", login.error());
    }

    @Test
    void sign_in_waits_for_the_welcome() {
        LoginScreen login = new LoginScreen(driver).open();
        login.signIn(LoginScreen.USER, LoginScreen.PASSWORD);
        assertEquals("Welcome, mobium!", login.welcome());
    }
}
