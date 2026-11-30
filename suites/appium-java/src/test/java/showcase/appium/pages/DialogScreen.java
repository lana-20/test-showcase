package showcase.appium.pages;

import io.appium.java_client.AppiumBy;
import io.appium.java_client.android.AndroidDriver;
import io.qameta.allure.Allure;
import org.openqa.selenium.By;

/** A two-button alert; the app says which button answered it, on dialogOutcome. */
public final class DialogScreen extends Screen {
    private static final By MESSAGE = AppiumBy.id("android:id/message");
    private static final By DISCARD = AppiumBy.id("android:id/button1");
    private static final By OUTCOME = rid("dialogOutcome");

    public DialogScreen(AndroidDriver driver) {
        super(driver);
    }

    public DialogScreen open() {
        new HomeScreen(driver).waitShown().open("dialogs", "Dialog Demo");
        visible(OUTCOME);
        return this;
    }

    public String openTwoButtonDialog() {
        return Allure.step("Open the two-button dialog", () -> {
            clickable(rid("twoButtonBtn")).click();
            return textOf(MESSAGE);
        });
    }

    public void discard() {
        Allure.step("Press Discard", () -> clickable(DISCARD).click());
    }

    public void waitForOutcome(String outcome) {
        waitForText(OUTCOME, outcome);
    }
}
