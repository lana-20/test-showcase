package showcase.appium.support;

import io.appium.java_client.AppiumBy;
import io.appium.java_client.android.AndroidDriver;
import java.time.Duration;
import org.openqa.selenium.By;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

/**
 * A CI emulator sometimes raises "<app> isn't responding" (Close app / Wait)
 * over the app under test; on GitHub Actions it was the Pixel Launcher, over
 * MobiumApp. Appium has no dialog rules, so each session answers it once, as it
 * starts: if the dialog is up, press Wait and wait for it to go. No test is
 * retried, and a dialog that appears mid-test still fails that test.
 */
public final class SystemDialogs {
    private static final By WAIT = AppiumBy.id("android:id/aerr_wait");

    private SystemDialogs() {}

    public static void answerNotResponding(AndroidDriver driver) {
        if (driver.findElements(WAIT).isEmpty()) {
            return;
        }
        driver.findElement(WAIT).click();
        new WebDriverWait(driver, Duration.ofSeconds(10)).until(ExpectedConditions.invisibilityOfElementLocated(WAIT));
    }
}
