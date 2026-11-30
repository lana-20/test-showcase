package showcase.appium.pages;

import io.appium.java_client.android.AndroidDriver;
import io.qameta.allure.Allure;
import org.openqa.selenium.By;

public final class LoginScreen extends Screen {
    public static final String USER = "mobium";
    public static final String PASSWORD = "hunter2";
    private static final By USERNAME = rid("username");
    private static final By PASSWORD_FIELD = rid("password");
    private static final By SUBMIT = rid("loginBtn");
    private static final By ERROR = rid("loginError");
    private static final By WELCOME = rid("welcomeText");

    public LoginScreen(AndroidDriver driver) {
        super(driver);
    }

    public LoginScreen open() {
        new HomeScreen(driver).waitShown().open("login", "Login Demo");
        visible(USERNAME);
        return this;
    }

    public void signIn(String username, String password) {
        Allure.step("Sign in as \"" + username + "\"", () -> {
            visible(USERNAME).sendKeys(username);
            visible(PASSWORD_FIELD).sendKeys(password);
            clickable(SUBMIT).click();
        });
    }

    public String error() {
        return textOf(ERROR);
    }

    /** The sign-in takes a second; the explicit wait covers it. */
    public String welcome() {
        return textOf(WELCOME);
    }
}
