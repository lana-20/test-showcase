package showcase.appium.pages;

import io.appium.java_client.android.AndroidDriver;
import io.qameta.allure.Allure;

/** Checkboxes, radios and a switch. The app reports their state on one line, formState. */
public final class FormScreen extends Screen {
    public FormScreen(AndroidDriver driver) {
        super(driver);
    }

    public FormScreen open() {
        new HomeScreen(driver).waitShown().open("form", "Form Demo");
        visible(rid("formState"));
        return this;
    }

    public void tap(String testId) {
        Allure.step("Tap " + testId, () -> clickable(rid(testId)).click());
    }

    public void waitForState(String state) {
        waitForText(rid("formState"), state);
    }
}
